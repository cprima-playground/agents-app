"""
Quality control validation for persona summaries.

Implements validation checks from PLAN.md:
1. Hallucination minimization (grounding checks)
2. Structural validation (format, length, sections)
3. Content validation (citations, code blocks, links)
4. Cross-persona consistency checks
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from .models import PersonaConfig, PersonaSummary, SummaryCollection

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of validation checks."""

    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    checks: Dict[str, bool] = field(default_factory=dict)

    def add_error(self, message: str) -> None:
        """Add an error."""
        self.errors.append(message)
        self.passed = False

    def add_warning(self, message: str) -> None:
        """Add a warning."""
        self.warnings.append(message)

    def add_check(self, name: str, passed: bool, error_msg: Optional[str] = None) -> None:
        """Add a check result."""
        self.checks[name] = passed
        if not passed:
            self.passed = False
            if error_msg:
                self.errors.append(error_msg)

    def __str__(self) -> str:
        """String representation."""
        status = "PASSED" if self.passed else "FAILED"
        parts = [f"Validation {status}"]

        if self.errors:
            parts.append(f"Errors: {len(self.errors)}")
            for error in self.errors:
                parts.append(f"  - {error}")

        if self.warnings:
            parts.append(f"Warnings: {len(self.warnings)}")
            for warning in self.warnings:
                parts.append(f"  - {warning}")

        return "\n".join(parts)


class SummaryValidator:
    """Validate persona summaries for quality and consistency."""

    # Patterns for detecting potential issues
    TIMESTAMP_PATTERN = re.compile(r'\[?\d{1,2}:\d{2}\]?')
    CODE_BLOCK_PATTERN = re.compile(r'^```(\w+)?$', re.MULTILINE)  # Match code fence openings
    MARKDOWN_LINK_PATTERN = re.compile(r'\[([^\]]+)\]\(([^)]*)\)')  # Allow empty URLs
    MARKDOWN_HEADING_PATTERN = re.compile(r'^#{1,6}\s+', re.MULTILINE)

    # Suspicious phrases that might indicate hallucination
    HALLUCINATION_INDICATORS = [
        "as we all know",
        "it's well known that",
        "obviously",
        "clearly",
        "everyone knows",
        "it goes without saying",
    ]

    def __init__(self, strict: bool = False):
        """
        Initialize validator.

        Args:
            strict: If True, treat warnings as errors
        """
        self.strict = strict

    def validate_summary(
        self,
        summary: PersonaSummary,
        persona: PersonaConfig,
        original_transcript: str,
    ) -> ValidationResult:
        """
        Validate a single persona summary.

        Args:
            summary: The generated summary
            persona: Persona configuration
            original_transcript: Original transcript text (for grounding checks)

        Returns:
            ValidationResult with detailed check results
        """
        result = ValidationResult(passed=True)

        # 1. Length validation
        self._validate_length(summary, persona, result)

        # 2. Structural validation
        self._validate_structure(summary, persona, result)

        # 3. Markdown validation
        self._validate_markdown(summary, result)

        # 4. Grounding validation (if config requires)
        if persona.quality_controls and persona.quality_controls.require_timestamps:
            self._validate_grounding(summary, result)

        # 5. Code block validation
        self._validate_code_blocks(summary, result)

        # 6. Content validation against config rules
        if persona.quality_controls:
            self._validate_against_rules(summary, persona, original_transcript, result)

        # 7. Hallucination detection
        self._check_hallucination_indicators(summary, result)

        return result

    def validate_collection(
        self,
        collection: SummaryCollection,
        personas: List[PersonaConfig],
        original_transcript: str,
    ) -> Dict[str, ValidationResult]:
        """
        Validate all summaries in a collection.

        Args:
            collection: Summary collection to validate
            personas: Persona configurations
            original_transcript: Original transcript text

        Returns:
            Dictionary mapping persona_id to ValidationResult
        """
        results: Dict[str, ValidationResult] = {}

        # Get persona configs by ID
        persona_map = {p.id: p for p in personas}

        # Validate each summary individually
        for summary in collection.personas:
            persona = persona_map.get(summary.persona_id)
            if not persona:
                logger.warning(f"No config found for persona: {summary.persona_id}")
                continue

            result = self.validate_summary(summary, persona, original_transcript)
            results[summary.persona_id] = result

        # Cross-persona consistency checks
        self._validate_consistency(collection, results)

        return results

    def _validate_length(
        self,
        summary: PersonaSummary,
        persona: PersonaConfig,
        result: ValidationResult,
    ) -> None:
        """Validate summary length against persona config."""
        word_count = len(summary.summary.split())
        max_length = persona.summarization.max_length

        # Allow 20% over limit
        if word_count > max_length * 1.2:
            result.add_error(
                f"Summary too long: {word_count} words (max: {max_length})"
            )
        elif word_count > max_length:
            result.add_warning(
                f"Summary slightly over limit: {word_count} words (target: {max_length})"
            )

        result.add_check("length_ok", word_count <= max_length * 1.2)

    def _validate_structure(
        self,
        summary: PersonaSummary,
        persona: PersonaConfig,
        result: ValidationResult,
    ) -> None:
        """Validate summary structure (headings, sections)."""
        text = summary.summary

        # Check for markdown headings
        headings = self.MARKDOWN_HEADING_PATTERN.findall(text)
        has_structure = len(headings) > 0

        if not has_structure and persona.summarization.style == "structured":
            result.add_warning(
                f"Persona '{persona.name}' expects structured format but no headings found"
            )

        result.add_check("has_structure", has_structure or persona.summarization.style != "structured")

        # Check that summary is non-empty
        if not text.strip():
            result.add_error("Summary is empty")

        result.add_check("non_empty", bool(text.strip()))

    def _validate_markdown(self, summary: PersonaSummary, result: ValidationResult) -> None:
        """Validate markdown syntax."""
        text = summary.summary

        # Check for unmatched code block markers
        code_blocks = text.count("```")
        if code_blocks % 2 != 0:
            result.add_error("Unmatched code block markers (```)")

        result.add_check("code_blocks_balanced", code_blocks % 2 == 0)

        # Check for broken links (basic check)
        links = self.MARKDOWN_LINK_PATTERN.findall(text)
        for link_text, link_url in links:
            if not link_url or link_url.strip() == "":
                result.add_warning(f"Empty link URL for: {link_text}")

    def _validate_grounding(self, summary: PersonaSummary, result: ValidationResult) -> None:
        """Validate that summary includes timestamp citations."""
        text = summary.summary
        timestamps = self.TIMESTAMP_PATTERN.findall(text)

        has_timestamps = len(timestamps) > 0

        if not has_timestamps:
            result.add_error(
                "No timestamp citations found. Persona requires timestamp grounding."
            )

        result.add_check("has_timestamps", has_timestamps)

        # Count approximate citations
        if has_timestamps:
            logger.debug(f"Found {len(timestamps)} timestamp references")

    def _validate_code_blocks(self, summary: PersonaSummary, result: ValidationResult) -> None:
        """Validate code blocks have language identifiers."""
        text = summary.summary

        # Find all code blocks
        code_blocks = self.CODE_BLOCK_PATTERN.findall(text)

        # Check for blocks without language identifier
        unlabeled_blocks = [block for block in code_blocks if not block]

        if unlabeled_blocks:
            result.add_warning(
                f"Found {len(unlabeled_blocks)} code block(s) without language identifier"
            )

        # Don't fail validation for missing language tags, just warn
        # Only record check for tracking purposes
        result.checks["code_blocks_labeled"] = len(unlabeled_blocks) == 0 or len(code_blocks) == 0

    def _validate_against_rules(
        self,
        summary: PersonaSummary,
        persona: PersonaConfig,
        original_transcript: str,
        result: ValidationResult,
    ) -> None:
        """Validate against persona-specific rules."""
        if not persona.quality_controls or not persona.quality_controls.validation_rules:
            return

        text = summary.summary.lower()
        original_lower = original_transcript.lower()

        for rule in persona.quality_controls.validation_rules:
            rule_lower = rule.lower()

            # Rule: "All technical terms must appear in source transcript"
            if "technical terms must appear" in rule_lower:
                # Extract potential technical terms (capitalized words, camelCase, etc.)
                technical_terms = re.findall(r'\b[A-Z][a-zA-Z0-9]*(?:[A-Z][a-z0-9]*)*\b', summary.summary)

                missing_terms = []
                for term in technical_terms:
                    if term.lower() not in original_lower:
                        missing_terms.append(term)

                if missing_terms and len(missing_terms) > 3:  # Allow some flexibility
                    result.add_warning(
                        f"Several technical terms not found in transcript: {', '.join(missing_terms[:3])}..."
                    )

            # Rule: "Code examples must include language identifier"
            if "code examples must include language" in rule_lower:
                # Already checked in _validate_code_blocks
                pass

    def _check_hallucination_indicators(
        self,
        summary: PersonaSummary,
        result: ValidationResult,
    ) -> None:
        """Check for phrases that might indicate hallucination."""
        text = summary.summary.lower()

        found_indicators = []
        for indicator in self.HALLUCINATION_INDICATORS:
            if indicator in text:
                found_indicators.append(indicator)

        if found_indicators:
            result.add_warning(
                f"Potential hallucination indicators found: {', '.join(found_indicators)}"
            )

    def _validate_consistency(
        self,
        collection: SummaryCollection,
        results: Dict[str, ValidationResult],
    ) -> None:
        """
        Cross-persona consistency checks.

        Checks that all personas agree on basic facts about the video.
        """
        if len(collection.personas) < 2:
            return  # Need at least 2 summaries to check consistency

        # Extract key facts mentioned in each summary
        facts_by_persona: Dict[str, Set[str]] = {}

        for summary in collection.personas:
            # Extract technology/tool names (simple heuristic)
            tools = set()

            # Look for capitalized terms that might be technologies
            capitalized = re.findall(r'\b[A-Z][a-zA-Z0-9]*(?:[A-Z][a-z0-9]*)*\b', summary.summary)
            tools.update(capitalized)

            facts_by_persona[summary.persona_id] = tools

        # Check for major disagreements
        # If one persona mentions a tool many times and another never mentions it, flag it
        all_tools = set()
        for tools in facts_by_persona.values():
            all_tools.update(tools)

        # Count mentions across personas
        tool_counts = {tool: 0 for tool in all_tools}
        for tools in facts_by_persona.values():
            for tool in tools:
                tool_counts[tool] += 1

        # Find tools mentioned by most personas but missing in some
        num_personas = len(collection.personas)
        for tool, count in tool_counts.items():
            if count >= num_personas / 2 and count < num_personas:
                # Tool mentioned by majority but not all
                missing_personas = [
                    pid for pid, tools in facts_by_persona.items()
                    if tool not in tools
                ]

                for persona_id in missing_personas:
                    if persona_id in results:
                        results[persona_id].add_warning(
                            f"Possible inconsistency: '{tool}' mentioned by {count}/{num_personas} personas"
                        )
