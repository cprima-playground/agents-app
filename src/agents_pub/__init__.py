"""agents-pub: Local utilities for the agents-pub repository."""

__version__ = "0.1.0"

from .transcript_utils import (
    build_llm_input,
    build_llm_input_from_transcript,
    get_adapter,
    register_adapter,
    list_adapters,
    clear_adapters,
    TranscriptAdapter,
    YouTubeTranscriptAdapter,
)

from .personas import (
    PersonaConfig,
    PersonaSummary,
    SummaryCollection,
    PersonaLoader,
    load_personas,
    PersonaSummarizer,
    SummaryValidator,
    GenerationConfig,
    ExtractionResult,
    ValidationResult,
)

__all__ = [
    # Transcript utilities
    "build_llm_input",
    "build_llm_input_from_transcript",
    "get_adapter",
    "register_adapter",
    "list_adapters",
    "clear_adapters",
    "TranscriptAdapter",
    "YouTubeTranscriptAdapter",
    # Persona system
    "PersonaConfig",
    "PersonaSummary",
    "SummaryCollection",
    "PersonaLoader",
    "load_personas",
    "PersonaSummarizer",
    "SummaryValidator",
    "GenerationConfig",
    "ExtractionResult",
    "ValidationResult",
    "__version__",
]
