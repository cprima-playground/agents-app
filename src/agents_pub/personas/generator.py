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
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from openai import OpenAI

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


@dataclass
class GenerationConfig:
    """Configuration for LLM generation."""

    api_key: str
    model: str = "anthropic/claude-3.5-sonnet"
    base_url: str = "https://openrouter.ai/api/v1"
    max_retries: int = 3
    timeout_seconds: int = 60
    site_url: Optional[str] = None
    site_name: Optional[str] = None

    @classmethod
    def from_env(cls) -> 'GenerationConfig':
        """Load configuration from environment variables."""
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        if not api_key:
            raise ValueError(
                "OPENROUTER_API_KEY not found in environment. "
                "Please set it in .env file or environment."
            )

        return cls(
            api_key=api_key,
            model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            timeout_seconds=int(os.getenv("TIMEOUT_SECONDS", "60")),
            site_url=os.getenv("OPENROUTER_SITE_URL"),
            site_name=os.getenv("OPENROUTER_SITE_NAME", "agents-pub"),
        )


class OpenRouterClient:
    """Client for OpenRouter API with retry logic."""

    def __init__(self, config: GenerationConfig):
        """Initialize client with configuration."""
        self.config = config
        self.client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=config.timeout_seconds,
        )

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> tuple[str, int]:
        """
        Call OpenRouter API with retry logic.

        Args:
            system_prompt: System prompt for the model
            user_prompt: User prompt for the model
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Tuple of (response_text, token_count)

        Raises:
            Exception: If all retries fail
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # Build headers
        headers = {}
        if self.config.site_url:
            headers["HTTP-Referer"] = self.config.site_url
        if self.config.site_name:
            headers["X-Title"] = self.config.site_name

        last_error = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                logger.info(f"API call attempt {attempt}/{self.config.max_retries}")

                response = self.client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    extra_headers=headers,
                )

                content = response.choices[0].message.content or ""
                tokens = response.usage.total_tokens if response.usage else 0

                logger.info(f"API call succeeded: {tokens} tokens used")
                return content, tokens

            except Exception as e:
                last_error = e
                logger.warning(f"API call attempt {attempt} failed: {e}")

                if attempt < self.config.max_retries:
                    # Exponential backoff: 2^attempt seconds
                    wait_time = 2 ** attempt
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)

        # All retries failed
        raise Exception(f"All {self.config.max_retries} API call attempts failed: {last_error}")


class PersonaSummarizer:
    """Generate persona-specific summaries from transcripts."""

    PROMPT_VERSION = "0.1.0"

    def __init__(self, config: Optional[GenerationConfig] = None):
        """
        Initialize summarizer.

        Args:
            config: Generation configuration (defaults to environment config)
        """
        self.config = config or GenerationConfig.from_env()
        self.client = OpenRouterClient(self.config)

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
            model_used=self.config.model,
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

Output must be valid JSON matching the specified schema."""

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

Ensure all timestamps are accurate and all content is grounded in the transcript."""

        try:
            response_text, tokens = self.client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=3000,
                temperature=0.1,  # Low temperature for factual extraction
            )

            # Parse JSON response
            # Strip markdown code blocks if present
            response_text = response_text.strip()
            if response_text.startswith("```"):
                # Remove ```json and ``` markers
                lines = response_text.split("\n")
                response_text = "\n".join(lines[1:-1])

            data = json.loads(response_text)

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
                model_used=self.config.model,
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
