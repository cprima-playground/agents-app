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

Example:
    >>> from agents_pub.personas import load_personas, PersonaLoader
    >>> # Load all personas
    >>> personas = load_personas()
    >>> for persona in personas:
    ...     print(f"{persona.name}: {persona.description}")
    >>> # Or use the loader for more control
    >>> loader = PersonaLoader()
    >>> developer = loader.get_persona("developer")
    >>> print(developer.summarization.approach)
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
]
