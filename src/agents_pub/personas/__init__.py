"""
Persona-based content summarization.

This package provides persona-based content generation, allowing different
types of users (developers, architects, managers, etc.) to get tailored
summaries of the same content.

Public API:
    PersonaConfig - Persona configuration model
    PersonaSummary - Generated summary model
    SummaryCollection - Collection of summaries
    PersonaLoader - Load personas from JSON config
    load_personas - Convenience function to load all personas
    PersonaSummarizer - Generate summaries from transcripts
    SummaryValidator - Validate summary quality
    GenerationConfig - LLM generation configuration

Example:
    >>> from agents_pub.personas import load_personas, PersonaSummarizer
    >>> from agents_pub.transcript_utils import build_llm_input
    >>>
    >>> # Load personas and generate summaries
    >>> personas = load_personas()
    >>> summarizer = PersonaSummarizer()
    >>>
    >>> transcript_text = build_llm_input(transcript_json)
    >>> collection = summarizer.generate_summaries(
    ...     transcript_text=transcript_text,
    ...     personas=personas,
    ...     metadata={"title": "Video Title", "id": "abc123"}
    ... )
    >>>
    >>> # Validate summaries
    >>> from agents_pub.personas import SummaryValidator
    >>> validator = SummaryValidator()
    >>> results = validator.validate_collection(collection, personas, transcript_text)
"""

from .models import (
    PersonaConfig,
    PersonaSummary,
    SummaryCollection,
    PersonaSummarization,
    PersonaPromptTemplate,
    PersonaQualityControls,
    PersonaTaxonomy,
    PersonaOutput,
)
from .loader import PersonaLoader, load_personas
from .generator import (
    PersonaSummarizer,
    OpenRouterClient,
    GenerationConfig,
    ExtractionResult,
)
from .validator import SummaryValidator, ValidationResult

__all__ = [
    # Primary models
    "PersonaConfig",
    "PersonaSummary",
    "SummaryCollection",
    # Configuration components
    "PersonaSummarization",
    "PersonaPromptTemplate",
    "PersonaQualityControls",
    "PersonaTaxonomy",
    "PersonaOutput",
    # Loader
    "PersonaLoader",
    "load_personas",
    # Generator
    "PersonaSummarizer",
    "OpenRouterClient",
    "GenerationConfig",
    "ExtractionResult",
    # Validator
    "SummaryValidator",
    "ValidationResult",
]
