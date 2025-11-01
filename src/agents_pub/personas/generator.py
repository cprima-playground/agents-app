"""
Persona-based summary generation using OpenRouter API.

This module implements a two-pass hierarchical refinement approach:
1. Extraction Pass: Extract structured information from transcript
2. Synthesis Pass: Generate persona-specific summaries from extraction

Quality controls ensure grounded, consistent outputs across personas.
"""

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..llm import LLMProvider, get_client
from .models import PersonaConfig, PersonaSummary, SummaryCollection

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Structured extraction from transcript (Pass 1 output)."""

    main_topics: List[str]
    technologies: List[str]
    code_snippets: List[Dict[str, str]]  # {"language": "python", "code": "...", "timestamp": "5:30"}
    core_concepts: List[Dict[str, str]]  # {"concept": "...", "explanation": "...", "timestamp": "..."}
    quotes: List[Dict[str, str]]  # {"text": "...", "timestamp": "...", "speaker": "..."}
    resources: List[Dict[str, str]]  # {"type": "github", "url": "...", "title": "..."}

    # Metadata
    extraction_hash: str = ""
    extracted_at: str = ""
    token_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "main_topics": self.main_topics,
            "technologies": self.technologies,
            "code_snippets": self.code_snippets,
            "core_concepts": self.core_concepts,
            "quotes": self.quotes,
            "resources": self.resources,
            "extraction_hash": self.extraction_hash,
            "extracted_at": self.extracted_at,
            "token_count": self.token_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ExtractionResult':
        """Create from dictionary."""
        return cls(
            main_topics=data.get("main_topics", []),
            technologies=data.get("technologies", []),
            code_snippets=data.get("code_snippets", []),
            core_concepts=data.get("core_concepts", []),
            quotes=data.get("quotes", []),
            resources=data.get("resources", []),
            extraction_hash=data.get("extraction_hash", ""),
            extracted_at=data.get("extracted_at", ""),
            token_count=data.get("token_count", 0),
        )


class PersonaSummarizer:
    """Generate persona-specific summaries from transcripts."""

    PROMPT_VERSION = "0.1.0"

    def __init__(self, client: Optional[LLMProvider] = None):
        """
        Initialize summarizer.

        Args:
            client: LLM provider instance (defaults to OpenRouter from env)
        """
        self.client = client or get_client()

    def generate_summaries(
        self,
        transcript_text: str,
        personas: List[PersonaConfig],
        metadata: Optional[Dict[str, Any]] = None,
        video_id: Optional[str] = None,
    ) -> SummaryCollection:
        """
        Generate summaries for all personas using two-pass approach.

        Args:
            transcript_text: Full transcript text (from build_llm_input)
            personas: List of persona configurations
            metadata: Optional video metadata (title, creator, etc.)
            video_id: Optional video ID for hash generation

        Returns:
            SummaryCollection with all persona summaries and metadata

        Raises:
            Exception: If extraction pass fails or all personas fail
        """
        metadata = metadata or {}
        video_id = video_id or metadata.get("id", "unknown")

        logger.info(f"Generating summaries for {len(personas)} personas")

        # Pass 1: Extraction
        logger.info("Starting extraction pass...")
        extraction = self._extract_structured_info(transcript_text, metadata)

        # Pass 2: Synthesis for each persona
        logger.info("Starting synthesis pass...")
        summaries: List[PersonaSummary] = []

        for persona in personas:
            if not persona.enabled:
                logger.info(f"Skipping disabled persona: {persona.id}")
                continue

            try:
                logger.info(f"Generating summary for persona: {persona.name}")
                summary = self._synthesize_persona_summary(
                    extraction=extraction,
                    persona=persona,
                    metadata=metadata,
                )
                summaries.append(summary)

            except Exception as e:
                logger.error(f"Failed to generate summary for {persona.name}: {e}")
                # Continue with other personas (graceful degradation)

        if not summaries:
            raise Exception("Failed to generate any summaries")

        # Build collection
        return SummaryCollection(
            video_id=video_id,
            video_title=metadata.get("title", ""),
            personas=summaries,
            extraction=extraction.to_dict(),
            generated_at=datetime.now(timezone.utc).isoformat(),
            model_used=self.client.model_name,
            prompt_version=self.PROMPT_VERSION,
        )

    def _extract_structured_info(
        self,
        transcript_text: str,
        metadata: Dict[str, Any],
    ) -> ExtractionResult:
        """
        Pass 1: Extract structured information from transcript.

        This creates a grounded, factual extraction that all personas will use.
        """
        system_prompt = """You are an expert content analyzer. Extract key information from video transcripts.

Your task is to create a structured, factual extraction that will be used to generate persona-specific summaries.

GROUNDING RULES:
- Only extract information explicitly mentioned in the transcript
- Always note timestamps for key points (format: [MM:SS])
- Be precise with technical terms, tool names, and code
- If something is unclear, note it as such
- Do NOT add your own interpretations or knowledge

OUTPUT FORMAT:
- Output ONLY valid JSON matching the specified schema
- Do NOT include any explanatory text before or after the JSON
- Do NOT add notes, comments, or additional explanations
- The response must be parseable as pure JSON"""

        title = metadata.get("title", "Unknown")
        duration = metadata.get("duration", "Unknown")

        user_prompt = f"""Video Title: {title}
Duration: {duration}

Transcript:
{transcript_text}

Extract the following information as JSON:

{{
  "main_topics": ["topic 1", "topic 2", ...],
  "technologies": ["tool/library/framework names mentioned"],
  "code_snippets": [
    {{
      "language": "python",
      "code": "exact code from transcript",
      "timestamp": "5:30",
      "description": "what this code does"
    }}
  ],
  "core_concepts": [
    {{
      "concept": "concept name",
      "explanation": "brief explanation from video",
      "timestamp": "3:15"
    }}
  ],
  "quotes": [
    {{
      "text": "exact quote from speaker",
      "timestamp": "7:45",
      "speaker": "speaker name if mentioned",
      "context": "why this quote is significant"
    }}
  ],
  "resources": [
    {{
      "type": "github|docs|article|video",
      "url": "url if mentioned",
      "title": "resource title",
      "timestamp": "10:20"
    }}
  ]
}}

IMPORTANT: Output ONLY the JSON object above with no additional text, explanations, or commentary before or after. Ensure all timestamps are accurate and all content is grounded in the transcript."""

        try:
            response_text, tokens = self.client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=3000,
                temperature=0.1,  # Low temperature for factual extraction
            )

            # DEBUG: Save raw response to workspace/temp
            from pathlib import Path
            import time
            debug_dir = Path("workspace/temp")
            debug_dir.mkdir(parents=True, exist_ok=True)
            debug_file = debug_dir / f"extraction_response_{int(time.time())}.txt"
            debug_file.write_text(response_text, encoding='utf-8')
            logger.info(f"Saved raw extraction response to: {debug_file}")

            # Parse JSON response
            # Strip markdown code blocks if present
            response_text = response_text.strip()
            if response_text.startswith("```"):
                # Remove ```json and ``` markers
                lines = response_text.split("\n")
                response_text = "\n".join(lines[1:-1])

            # Parse JSON - handle case where LLM adds extra text after JSON
            try:
                data = json.loads(response_text)
            except json.JSONDecodeError as e:
                # If there's extra data after the JSON, try parsing just the JSON part
                if "Extra data" in str(e):
                    # Find the end of the first complete JSON object
                    decoder = json.JSONDecoder()
                    data, idx = decoder.raw_decode(response_text)
                    logger.warning(f"LLM added extra text after JSON (ignored): {response_text[idx:].strip()[:100]}")
                else:
                    raise

            # Create hash of extraction for versioning
            extraction_str = json.dumps(data, sort_keys=True)
            extraction_hash = hashlib.sha256(extraction_str.encode()).hexdigest()[:8]

            extraction = ExtractionResult(
                main_topics=data.get("main_topics", []),
                technologies=data.get("technologies", []),
                code_snippets=data.get("code_snippets", []),
                core_concepts=data.get("core_concepts", []),
                quotes=data.get("quotes", []),
                resources=data.get("resources", []),
                extraction_hash=extraction_hash,
                extracted_at=datetime.now(timezone.utc).isoformat(),
                token_count=tokens,
            )

            logger.info(f"Extraction complete: {len(extraction.main_topics)} topics, "
                       f"{len(extraction.technologies)} technologies, "
                       f"{len(extraction.code_snippets)} code snippets")

            return extraction

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse extraction JSON: {e}")
            raise Exception(f"Extraction pass produced invalid JSON: {e}")

    def _synthesize_persona_summary(
        self,
        extraction: ExtractionResult,
        persona: PersonaConfig,
        metadata: Dict[str, Any],
    ) -> PersonaSummary:
        """
        Pass 2: Generate persona-specific summary from extraction.

        Uses persona configuration to tailor content, style, and focus.
        """
        system_prompt = persona.prompt_template.system_prompt

        # Build context from extraction
        extraction_context = f"""Extracted Information:

Main Topics: {', '.join(extraction.main_topics)}

Technologies/Tools: {', '.join(extraction.technologies)}

Code Snippets:
{self._format_code_snippets(extraction.code_snippets)}

Core Concepts:
{self._format_concepts(extraction.core_concepts)}

Notable Quotes:
{self._format_quotes(extraction.quotes)}

Resources:
{self._format_resources(extraction.resources)}"""

        # Get persona-specific requirements
        max_length = persona.summarization.max_length
        style = persona.summarization.style
        focus_areas = ", ".join(persona.summarization.focus_areas)

        user_prompt = f"""{persona.prompt_template.synthesis_prompt}

{extraction_context}

Video Metadata:
- Title: {metadata.get('title', 'Unknown')}
- Creator: {metadata.get('uploader', 'Unknown')}

Requirements:
- Maximum length: ~{max_length} words
- Style: {style}
- Focus on: {focus_areas}
- Format: Markdown
- Include tasks: {', '.join(persona.tasks)}

GROUNDING RULES:
- Only use information from the extraction above
- Reference timestamps for key points (format: [MM:SS])
- If information is missing, acknowledge it - do NOT invent details
- Use direct quotes when beneficial

Generate the summary now."""

        try:
            response_text, tokens = self.client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=max_length * 2,  # Approximate: 1 token ≈ 0.75 words
                temperature=0.5,  # Higher temperature for creative synthesis
            )

            # Create PersonaSummary
            summary = PersonaSummary(
                persona_id=persona.id,
                persona_name=persona.name,
                summary=response_text.strip(),
                generated_at=datetime.now(timezone.utc).isoformat(),
                model_used=self.client.model_name,
                token_count=tokens,
            )

            logger.info(f"Summary generated for {persona.name}: {tokens} tokens")

            return summary

        except Exception as e:
            logger.error(f"Synthesis failed for {persona.name}: {e}")
            raise

    @staticmethod
    def _format_code_snippets(snippets: List[Dict[str, str]]) -> str:
        """Format code snippets for context."""
        if not snippets:
            return "(No code snippets)"

        lines = []
        for snippet in snippets:
            lang = snippet.get("language", "text")
            code = snippet.get("code", "")
            timestamp = snippet.get("timestamp", "")
            desc = snippet.get("description", "")

            lines.append(f"[{timestamp}] {desc}")
            lines.append(f"```{lang}")
            lines.append(code)
            lines.append("```")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _format_concepts(concepts: List[Dict[str, str]]) -> str:
        """Format concepts for context."""
        if not concepts:
            return "(No core concepts identified)"

        lines = []
        for concept in concepts:
            name = concept.get("concept", "")
            explanation = concept.get("explanation", "")
            timestamp = concept.get("timestamp", "")

            lines.append(f"- [{timestamp}] **{name}**: {explanation}")

        return "\n".join(lines)

    @staticmethod
    def _format_quotes(quotes: List[Dict[str, str]]) -> str:
        """Format quotes for context."""
        if not quotes:
            return "(No notable quotes)"

        lines = []
        for quote in quotes:
            text = quote.get("text", "")
            timestamp = quote.get("timestamp", "")
            speaker = quote.get("speaker", "")
            context = quote.get("context", "")

            speaker_str = f" ({speaker})" if speaker else ""
            lines.append(f"[{timestamp}]{speaker_str}: \"{text}\"")
            if context:
                lines.append(f"  Context: {context}")

        return "\n".join(lines)

    @staticmethod
    def _format_resources(resources: List[Dict[str, str]]) -> str:
        """Format resources for context."""
        if not resources:
            return "(No resources mentioned)"

        lines = []
        for resource in resources:
            title = resource.get("title", "")
            url = resource.get("url", "")
            res_type = resource.get("type", "link")
            timestamp = resource.get("timestamp", "")

            lines.append(f"- [{timestamp}] {title} ({res_type}): {url}")

        return "\n".join(lines)
