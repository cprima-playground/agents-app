"""
Tests for persona generator module.

Tests LLM-based summary generation with mocked LLM provider.
"""

import json
import os
from datetime import datetime, timezone
from unittest.mock import Mock, patch

import pytest

from ..llm import LLMProvider
from ..personas.generator import PersonaSummarizer, ExtractionResult
from ..personas.models import PersonaConfig
from ..personas.loader import load_personas


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_env(monkeypatch):
    """Set up mock environment variables."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test_api_key")
    monkeypatch.setenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")


@pytest.fixture
def mock_llm_provider():
    """Create mock LLM provider implementing Protocol."""
    mock_provider = Mock(spec=LLMProvider)
    mock_provider.model_name = "anthropic/claude-3.5-sonnet"
    mock_provider.complete.return_value = ("Test response", 100)
    return mock_provider


@pytest.fixture
def sample_transcript():
    """Sample transcript text."""
    return """Title: MCP and Java Apps: Building a Client
Video ID: HQQavvdrAA0
---
[0:00] Welcome to this tutorial on building MCP clients with Java.
[0:15] We'll be using LangChain4j to integrate with Claude.
[0:30] First, let's set up our project dependencies.
[1:00] Here's the code to create a basic MCP client.
[1:30] You can find the full code on GitHub."""


@pytest.fixture
def sample_metadata():
    """Sample video metadata."""
    return {
        "title": "MCP and Java Apps: Building a Client",
        "id": "HQQavvdrAA0",
        "uploader": "Microsoft Developer",
        "duration": "15:30",
    }


@pytest.fixture
def sample_extraction():
    """Sample extraction result."""
    return ExtractionResult(
        main_topics=["MCP client", "Java integration", "LangChain4j"],
        technologies=["Java", "LangChain4j", "Claude", "GitHub"],
        code_snippets=[
            {
                "language": "java",
                "code": "Client client = new MCPClient();",
                "timestamp": "1:00",
                "description": "Basic MCP client initialization",
            }
        ],
        core_concepts=[
            {
                "concept": "MCP Protocol",
                "explanation": "Communication protocol for AI models",
                "timestamp": "0:15",
            }
        ],
        quotes=[
            {
                "text": "MCP makes it easy to integrate AI into your apps",
                "timestamp": "0:30",
                "speaker": "Bruno",
                "context": "Explaining benefits of MCP",
            }
        ],
        resources=[
            {
                "type": "github",
                "url": "https://github.com/example/mcp-java",
                "title": "MCP Java Client",
                "timestamp": "1:30",
            }
        ],
        extraction_hash="a3f2b9c1",
        extracted_at=datetime.now(timezone.utc).isoformat(),
        token_count=500,
    )


@pytest.fixture
def sample_persona():
    """Create a test persona config."""
    from ..personas.models import (
        PersonaSummarization,
        PersonaPromptTemplate,
        PersonaQualityControls,
    )

    return PersonaConfig(
        id="developer",
        name="Developer",
        description="Test developer persona",
        enabled=True,
        priority=1,
        output_format_version="0.1",
        summarization=PersonaSummarization(
            approach="extractive",
            style="bullet_points",
            focus_areas=["code examples", "APIs"],
            detail_level="comprehensive",
            max_length=500,
        ),
        tasks=["keypoints", "code_samples"],
        prompt_template=PersonaPromptTemplate(
            system_prompt="You are a developer analyst.",
            extraction_prompt="Extract code examples.",
            synthesis_prompt="Create developer summary.",
        ),
        quality_controls=PersonaQualityControls(
            require_timestamps=True,
            min_facts=5,
            max_hallucination_risk="low",
            validation_rules=["Code must have language tags"],
        ),
    )


# ============================================================================
# ExtractionResult Tests
# ============================================================================

def test_extraction_result_to_dict(sample_extraction):
    """Test conversion to dictionary."""
    data = sample_extraction.to_dict()

    assert data["main_topics"] == ["MCP client", "Java integration", "LangChain4j"]
    assert data["technologies"] == ["Java", "LangChain4j", "Claude", "GitHub"]
    assert len(data["code_snippets"]) == 1
    assert data["extraction_hash"] == "a3f2b9c1"


def test_extraction_result_from_dict():
    """Test creation from dictionary."""
    data = {
        "main_topics": ["Topic 1"],
        "technologies": ["Tech 1"],
        "code_snippets": [],
        "core_concepts": [],
        "quotes": [],
        "resources": [],
        "extraction_hash": "abc123",
        "extracted_at": "2025-10-31T12:00:00Z",
        "token_count": 100,
    }

    extraction = ExtractionResult.from_dict(data)

    assert extraction.main_topics == ["Topic 1"]
    assert extraction.technologies == ["Tech 1"]
    assert extraction.extraction_hash == "abc123"
    assert extraction.token_count == 100


# ============================================================================
# PersonaSummarizer Tests
# ============================================================================

def test_persona_summarizer_init_with_provider(mock_llm_provider):
    """Test summarizer initialization with provider."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    assert summarizer.client is mock_llm_provider


def test_persona_summarizer_init_from_env(mock_env):
    """Test summarizer initialization from environment."""
    from ..llm import reset_client
    reset_client()  # Clear cache

    summarizer = PersonaSummarizer()

    assert summarizer.client is not None
    assert summarizer.client.model_name == "anthropic/claude-3.5-sonnet"


def test_extraction_pass(mock_llm_provider, sample_transcript, sample_metadata):
    """Test extraction pass (Pass 1)."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    # Mock API response with valid JSON
    extraction_json = json.dumps({
        "main_topics": ["MCP", "Java"],
        "technologies": ["LangChain4j"],
        "code_snippets": [],
        "core_concepts": [],
        "quotes": [],
        "resources": [],
    })

    mock_llm_provider.complete.return_value = (extraction_json, 500)
    extraction = summarizer._extract_structured_info(
        sample_transcript,
        sample_metadata,
    )

    assert extraction.main_topics == ["MCP", "Java"]
    assert extraction.technologies == ["LangChain4j"]
    assert extraction.token_count == 500
    assert len(extraction.extraction_hash) == 8


def test_extraction_pass_strips_markdown_code_blocks(mock_llm_provider, sample_transcript, sample_metadata):
    """Test that extraction strips markdown code blocks from JSON."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    # Mock API response with markdown code block
    response = """```json
{
  "main_topics": ["Test"],
  "technologies": [],
  "code_snippets": [],
  "core_concepts": [],
  "quotes": [],
  "resources": []
}
```"""

    mock_llm_provider.complete.return_value = (response, 100)
    extraction = summarizer._extract_structured_info(
        sample_transcript,
        sample_metadata,
    )

    assert extraction.main_topics == ["Test"]


def test_extraction_pass_invalid_json_raises(mock_llm_provider, sample_transcript, sample_metadata):
    """Test that invalid JSON in extraction raises error."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    mock_llm_provider.complete.return_value = ("not valid json", 100)
    with pytest.raises(Exception, match="invalid JSON"):
        summarizer._extract_structured_info(
            sample_transcript,
            sample_metadata,
        )


def test_synthesis_pass(mock_llm_provider, sample_extraction, sample_persona, sample_metadata):
    """Test synthesis pass (Pass 2)."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    summary_text = """# Developer Summary

Key points:
- MCP protocol for AI integration
- Java client using LangChain4j

[1:00] Code example shows basic setup."""

    mock_llm_provider.complete.return_value = (summary_text, 300)
    summary = summarizer._synthesize_persona_summary(
        extraction=sample_extraction,
        persona=sample_persona,
        metadata=sample_metadata,
    )

    assert summary.persona_id == "developer"
    assert summary.persona_name == "Developer"
    assert "MCP protocol" in summary.summary
    assert summary.token_count == 300


def test_generate_summaries_full_pipeline(
    mock_llm_provider,
    sample_transcript,
    sample_metadata,
    sample_persona,
):
    """Test full generation pipeline with mocked API."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    # Mock both passes
    extraction_json = json.dumps({
        "main_topics": ["MCP", "Java"],
        "technologies": ["LangChain4j"],
        "code_snippets": [],
        "core_concepts": [],
        "quotes": [],
        "resources": [],
    })

    synthesis_text = "# Developer Summary\nKey points about MCP and Java."

    mock_llm_provider.complete.side_effect = [(extraction_json, 500), (synthesis_text, 300)]
    collection = summarizer.generate_summaries(
        transcript_text=sample_transcript,
        personas=[sample_persona],
        metadata=sample_metadata,
        video_id="HQQavvdrAA0",
    )

    assert collection.video_id == "HQQavvdrAA0"
    assert collection.video_title == "MCP and Java Apps: Building a Client"
    assert len(collection.personas) == 1
    assert collection.personas[0].persona_id == "developer"
    assert collection.model_used == "anthropic/claude-3.5-sonnet"
    assert collection.prompt_version == "0.1.0"


def test_generate_summaries_skips_disabled_personas(
    mock_llm_provider,
    sample_transcript,
    sample_metadata,
    sample_persona,
):
    """Test that disabled personas are skipped."""
    summarizer = PersonaSummarizer(client=mock_llm_provider)

    # Disable persona
    sample_persona.enabled = False

    extraction_json = json.dumps({
        "main_topics": [],
        "technologies": [],
        "code_snippets": [],
        "core_concepts": [],
        "quotes": [],
        "resources": [],
    })

    mock_llm_provider.complete.return_value = (extraction_json, 100)
    with pytest.raises(Exception, match="Failed to generate any summaries"):
        summarizer.generate_summaries(
            transcript_text=sample_transcript,
            personas=[sample_persona],
            metadata=sample_metadata,
        )


def test_generate_summaries_graceful_degradation(
    mock_llm_provider,
    sample_transcript,
    sample_metadata,
    sample_persona,
):
    """Test that one failing persona doesn't break others."""
    from ..personas.models import PersonaSummarization, PersonaPromptTemplate

    summarizer = PersonaSummarizer(client=mock_llm_provider)

    # Create two personas
    persona1 = sample_persona
    persona2 = PersonaConfig(
        id="architect",
        name="Architect",
        description="Test",
        enabled=True,
        priority=2,
        output_format_version="0.1",
        summarization=PersonaSummarization(
            approach="abstractive",
            style="structured",
            focus_areas=["architecture"],
            detail_level="moderate",
            max_length=600,
        ),
        tasks=["keypoints"],
        prompt_template=PersonaPromptTemplate(
            system_prompt="Architect prompt",
            extraction_prompt="Extract",
            synthesis_prompt="Synthesize",
        ),
    )

    extraction_json = json.dumps({
        "main_topics": ["MCP"],
        "technologies": [],
        "code_snippets": [],
        "core_concepts": [],
        "quotes": [],
        "resources": [],
    })

    synthesis_text = "# Summary\nTest summary."

    # First synthesis fails, second succeeds
    with patch.object(
        summarizer.client,
        'complete',
        side_effect=[
            (extraction_json, 100),  # Extraction
            Exception("API Error"),  # First persona fails
            (synthesis_text, 200),   # Second persona succeeds
        ],
    ):
        collection = summarizer.generate_summaries(
            transcript_text=sample_transcript,
            personas=[persona1, persona2],
            metadata=sample_metadata,
        )

    # Only second persona should be in collection
    assert len(collection.personas) == 1
    assert collection.personas[0].persona_id == "architect"


# ============================================================================
# Helper Method Tests
# ============================================================================

def test_format_code_snippets():
    """Test code snippet formatting."""
    snippets = [
        {
            "language": "python",
            "code": "print('hello')",
            "timestamp": "1:00",
            "description": "Test code",
        }
    ]

    formatted = PersonaSummarizer._format_code_snippets(snippets)

    assert "[1:00] Test code" in formatted
    assert "```python" in formatted
    assert "print('hello')" in formatted


def test_format_code_snippets_empty():
    """Test empty code snippets."""
    formatted = PersonaSummarizer._format_code_snippets([])
    assert "(No code snippets)" in formatted


def test_format_concepts():
    """Test concept formatting."""
    concepts = [
        {
            "concept": "MCP",
            "explanation": "Protocol for AI",
            "timestamp": "0:30",
        }
    ]

    formatted = PersonaSummarizer._format_concepts(concepts)

    assert "[0:30]" in formatted
    assert "**MCP**" in formatted
    assert "Protocol for AI" in formatted


def test_format_quotes():
    """Test quote formatting."""
    quotes = [
        {
            "text": "This is a test quote",
            "timestamp": "2:15",
            "speaker": "John",
            "context": "Explaining features",
        }
    ]

    formatted = PersonaSummarizer._format_quotes(quotes)

    assert "[2:15]" in formatted
    assert "(John)" in formatted
    assert "This is a test quote" in formatted
    assert "Context: Explaining features" in formatted


def test_format_resources():
    """Test resource formatting."""
    resources = [
        {
            "type": "github",
            "url": "https://github.com/example/repo",
            "title": "Example Repo",
            "timestamp": "5:00",
        }
    ]

    formatted = PersonaSummarizer._format_resources(resources)

    assert "[5:00]" in formatted
    assert "Example Repo" in formatted
    assert "github" in formatted
    assert "https://github.com/example/repo" in formatted
