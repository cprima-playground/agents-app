"""
Tests for loader improvements: importlib.resources, validation, and inheritance.

Tests the three key improvements to PersonaLoader:
1. Portable path resolution using importlib.resources
2. JSON Schema validation
3. Persona inheritance resolution
"""

import json
import tempfile
from pathlib import Path

import pytest

from ..personas.loader import PersonaLoader, load_personas


# ============================================================================
# Bundled Data Loading Tests (importlib.resources)
# ============================================================================

def test_load_from_bundled_data():
    """Test loading from bundled package data (no explicit path)."""
    # Default behavior should load from bundled data
    loader = PersonaLoader()
    personas = loader.load_all()

    # Should load the 5 default personas
    assert len(personas) == 5
    assert loader.get_config_version() == "0.1.0"

    # Verify persona IDs
    ids = {p.id for p in personas}
    assert ids == {"developer", "architect", "technical_writer", "learner", "manager"}


def test_load_personas_convenience_function():
    """Test load_personas() convenience function uses bundled data."""
    personas = load_personas()

    assert len(personas) == 5
    assert all(p.id in {"developer", "architect", "technical_writer", "learner", "manager"} for p in personas)


def test_load_from_explicit_path():
    """Test loading from explicit path still works."""
    # Create a custom personas file
    custom_data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "custom_persona",
                "name": "Custom",
                "description": "Custom test persona",
                "enabled": True,
                "priority": 1,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["testing"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(custom_data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        personas = loader.load_all()

        assert len(personas) == 1
        assert personas[0].id == "custom_persona"

    finally:
        temp_path.unlink()


# ============================================================================
# JSON Schema Validation Tests
# ============================================================================

def test_validation_passes_for_valid_config():
    """Test that valid config passes schema validation."""
    # Loading default config should not raise
    loader = PersonaLoader()
    personas = loader.load_all()

    assert len(personas) > 0  # Successfully loaded


def test_validation_fails_for_invalid_version():
    """Test that invalid version format fails validation."""
    invalid_data = {
        "version": "invalid_version",  # Must be X.Y.Z format
        "personas": [
            {
                "id": "test",
                "name": "Test",
                "description": "Test",
                "enabled": True,
                "priority": 1,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["test"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(invalid_data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        with pytest.raises(ValueError, match="validation failed"):
            loader.load_all()

    finally:
        temp_path.unlink()


def test_validation_fails_for_missing_required_field():
    """Test that missing required fields fail validation."""
    invalid_data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "test",
                # Missing "name" field (required)
                "description": "Test",
                "enabled": True,
                "priority": 1,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["test"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(invalid_data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        with pytest.raises(ValueError, match="validation failed"):
            loader.load_all()

    finally:
        temp_path.unlink()


def test_validation_fails_for_invalid_id_format():
    """Test that invalid persona ID format fails validation."""
    invalid_data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "Invalid-ID",  # Must be lowercase snake_case
                "name": "Test",
                "description": "Test",
                "enabled": True,
                "priority": 1,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["test"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(invalid_data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        with pytest.raises(ValueError, match="validation failed"):
            loader.load_all()

    finally:
        temp_path.unlink()


# ============================================================================
# Inheritance Resolution Tests
# ============================================================================

def test_inheritance_basic():
    """Test basic inheritance from one persona to another."""
    data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "base",
                "name": "Base",
                "description": "Base persona",
                "enabled": True,
                "priority": 10,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["base_focus"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Base system",
                    "extraction_prompt": "Base extraction",
                    "synthesis_prompt": "Base synthesis"
                }
            },
            {
                "id": "derived",
                "name": "Derived",
                "description": "Derived persona",
                "enabled": True,
                "priority": 5,  # Override base priority
                "inherit_from": "base",
                "summarization": {
                    "focus_areas": ["derived_focus"]  # Override base focus
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        personas = loader.load_all()

        # Get derived persona
        derived = [p for p in personas if p.id == "derived"][0]

        # Should inherit from base
        assert derived.name == "Derived"  # Own value
        assert derived.priority == 5  # Overridden value
        assert derived.summarization.approach == "extractive"  # Inherited
        assert derived.summarization.style == "bullet_points"  # Inherited
        assert derived.summarization.focus_areas == ["derived_focus"]  # Overridden
        assert derived.prompt_template.system_prompt == "Base system"  # Inherited

    finally:
        temp_path.unlink()


def test_inheritance_chain():
    """Test multi-level inheritance chain (A -> B -> C)."""
    data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "base",
                "name": "Base",
                "description": "Base persona",
                "enabled": True,
                "priority": 30,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["base"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Base",
                    "extraction_prompt": "Base",
                    "synthesis_prompt": "Base"
                }
            },
            {
                "id": "middle",
                "name": "Middle",
                "description": "Middle persona",
                "enabled": True,
                "priority": 20,
                "inherit_from": "base",
                "summarization": {
                    "style": "structured"  # Override
                }
            },
            {
                "id": "final",
                "name": "Final",
                "description": "Final persona",
                "enabled": True,
                "priority": 10,
                "inherit_from": "middle",
                "summarization": {
                    "approach": "abstractive"  # Override
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        personas = loader.load_all()

        # Get final persona
        final = [p for p in personas if p.id == "final"][0]

        # Should have values from entire chain
        assert final.summarization.approach == "abstractive"  # Own override
        assert final.summarization.style == "structured"  # From middle
        assert final.summarization.focus_areas == ["base"]  # From base
        assert final.priority == 10  # Own value

    finally:
        temp_path.unlink()


def test_inheritance_missing_base_raises():
    """Test that referencing non-existent base persona raises error."""
    data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "derived",
                "name": "Derived",
                "description": "Derived persona",
                "enabled": True,
                "priority": 5,
                "inherit_from": "nonexistent",  # Base doesn't exist
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["test"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        with pytest.raises(ValueError, match="not found"):
            loader.load_all()

    finally:
        temp_path.unlink()


def test_inheritance_circular_reference_raises():
    """Test that circular inheritance raises error."""
    data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "persona_a",
                "name": "A",
                "description": "Persona A",
                "enabled": True,
                "priority": 1,
                "inherit_from": "persona_b",  # A -> B
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["test"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            },
            {
                "id": "persona_b",
                "name": "B",
                "description": "Persona B",
                "enabled": True,
                "priority": 2,
                "inherit_from": "persona_a",  # B -> A (circular!)
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["test"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Test",
                    "extraction_prompt": "Test",
                    "synthesis_prompt": "Test"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        loader = PersonaLoader(config_path=temp_path)
        with pytest.raises(ValueError, match="Circular inheritance"):
            loader.load_all()

    finally:
        temp_path.unlink()


def test_inheritance_duplicate_id_warning(caplog):
    """Test that duplicate persona IDs produce warning."""
    data = {
        "version": "0.1.0",
        "personas": [
            {
                "id": "duplicate",
                "name": "First",
                "description": "First duplicate",
                "enabled": True,
                "priority": 1,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "extractive",
                    "style": "bullet_points",
                    "focus_areas": ["first"],
                    "detail_level": "comprehensive",
                    "max_length": 500
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "First",
                    "extraction_prompt": "First",
                    "synthesis_prompt": "First"
                }
            },
            {
                "id": "duplicate",  # Duplicate ID
                "name": "Second",
                "description": "Second duplicate",
                "enabled": True,
                "priority": 2,
                "output_format_version": "0.1",
                "summarization": {
                    "approach": "abstractive",
                    "style": "structured",
                    "focus_areas": ["second"],
                    "detail_level": "moderate",
                    "max_length": 600
                },
                "tasks": ["keypoints"],
                "prompt_template": {
                    "system_prompt": "Second",
                    "extraction_prompt": "Second",
                    "synthesis_prompt": "Second"
                }
            }
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = Path(f.name)

    try:
        with caplog.at_level("WARNING"):
            loader = PersonaLoader(config_path=temp_path)
            personas = loader.load_all()

            # Should load only one (second overrides first)
            assert len(personas) == 1
            assert personas[0].name == "Second"

            # Should have warning
            assert "Duplicate persona ID" in caplog.text

    finally:
        temp_path.unlink()


def test_no_inheritance_from_field():
    """Test that personas without inherit_from load normally."""
    # This should work fine (just like original loader)
    loader = PersonaLoader()
    personas = loader.load_all()

    # All default personas have no inheritance
    assert len(personas) == 5
    for persona in personas:
        # inherit_from should be None after loading
        assert persona.inherit_from is None
