"""
Tests for transcript_utils module.

Tests both the new build_llm_input and legacy build_llm_input_from_transcript functions.
"""

import pytest

from ..transcript_utils import (
    build_llm_input,
    build_llm_input_from_transcript,
    register_adapter,
    list_adapters,
    clear_adapters,
    TranscriptAdapter,
)


def test_happy_path_dict_items():
    """Test with dict items containing start timestamps and text."""
    transcript = {
        "metadata": {"title": "Test Video", "id": "abc123"},
        "extracted_paragraphs": [
            {"start": "0:00", "text": "First paragraph"},
            {"start": "0:30", "text": "Second paragraph"},
            {"start": "1:00", "text": "Third paragraph"},
        ]
    }

    result = build_llm_input_from_transcript(transcript)

    assert "Title: Test Video" in result
    assert "Video ID: abc123" in result
    assert "[0:00] First paragraph" in result
    assert "[0:30] Second paragraph" in result
    assert "[1:00] Third paragraph" in result
    assert "---" in result


def test_string_items():
    """Test with string items (no timestamps)."""
    transcript = {
        "metadata": {"title": "String Test"},
        "extracted_paragraphs": [
            "First line as string",
            "Second line as string",
            "Third line as string",
        ]
    }

    result = build_llm_input_from_transcript(transcript)

    assert "Title: String Test" in result
    assert "First line as string" in result
    assert "Second line as string" in result
    assert "Third line as string" in result
    # No timestamps should appear
    assert "[" not in result.split("---")[1]  # Check body only


def test_mixed_items():
    """Test with mix of dict and string items."""
    transcript = {
        "extracted_paragraphs": [
            {"start": "0:00", "text": "Timestamped paragraph"},
            "Plain string paragraph",
            {"start": "1:00", "text": "Another timestamped"},
        ]
    }

    result = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert "[0:00] Timestamped paragraph" in result
    assert "Plain string paragraph" in result
    assert "[1:00] Another timestamped" in result


def test_missing_key():
    """Test that missing extracted_paragraphs raises ValueError."""
    transcript = {"metadata": {"title": "No content"}}

    with pytest.raises(ValueError, match="No suitable transcript adapter"):
        build_llm_input_from_transcript(transcript)


def test_empty_paragraphs():
    """Test that empty extracted_paragraphs raises ValueError."""
    transcript = {
        "metadata": {"title": "Empty"},
        "extracted_paragraphs": []
    }

    with pytest.raises(ValueError, match="empty extracted_paragraphs"):
        build_llm_input_from_transcript(transcript)


def test_empty_text():
    """Test that items with empty text are skipped."""
    transcript = {
        "extracted_paragraphs": [
            {"start": "0:00", "text": "Valid text"},
            {"start": "0:30", "text": ""},  # Empty text
            {"start": "1:00", "text": "   "},  # Whitespace only
            "Valid string",
            "",  # Empty string
            "   ",  # Whitespace string
            {"start": "2:00", "text": "Another valid"},
        ]
    }

    result = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert "[0:00] Valid text" in result
    assert "Valid string" in result
    assert "[2:00] Another valid" in result
    # Empty items should not appear
    assert result.count("\n") == 2  # Only 3 valid items = 2 newlines


def test_no_metadata():
    """Test with include_metadata=False."""
    transcript = {
        "metadata": {"title": "Should Not Appear", "id": "hidden"},
        "extracted_paragraphs": [
            "First paragraph",
            "Second paragraph",
        ]
    }

    result = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert "Should Not Appear" not in result
    assert "hidden" not in result
    assert "Title:" not in result
    assert "Video ID:" not in result
    assert "---" not in result
    assert "First paragraph" in result
    assert "Second paragraph" in result


def test_missing_metadata_fields():
    """Test that missing title/id doesn't break the function."""
    transcript = {
        "metadata": {},  # No title or id
        "extracted_paragraphs": ["Some content"]
    }

    result = build_llm_input_from_transcript(transcript)

    # Should not crash, should just have the content
    assert "Some content" in result
    # No metadata header should appear
    assert "Title:" not in result
    assert "Video ID:" not in result


def test_custom_line_separator():
    """Test with custom line separator."""
    transcript = {
        "extracted_paragraphs": [
            "First line",
            "Second line",
            "Third line",
        ]
    }

    result = build_llm_input_from_transcript(
        transcript,
        include_metadata=False,
        line_separator=" | "
    )

    assert result == "First line | Second line | Third line"


def test_alternative_dict_fields():
    """Test that 'content' field works as alternative to 'text'."""
    transcript = {
        "extracted_paragraphs": [
            {"start": "0:00", "content": "Using content field"},
            {"timestamp": "0:30", "text": "Using timestamp field"},
        ]
    }

    result = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert "[0:00] Using content field" in result
    assert "[0:30] Using timestamp field" in result


def test_prefers_start_over_timestamp():
    """Test that 'start' is preferred over 'timestamp' when both present."""
    transcript = {
        "extracted_paragraphs": [
            {"start": "0:00", "timestamp": "0:10", "text": "Should use start"},
        ]
    }

    result = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert "[0:00] Should use start" in result
    assert "[0:10]" not in result


def test_none_items_skipped():
    """Test that None items are gracefully skipped."""
    transcript = {
        "extracted_paragraphs": [
            "Valid text",
            None,
            {"start": "0:30", "text": "More valid text"},
        ]
    }

    result = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert "Valid text" in result
    assert "[0:30] More valid text" in result
    assert result.count("\n") == 1  # Only 2 valid items


def test_all_empty_items_raises():
    """Test that all empty/invalid items raises ValueError."""
    transcript = {
        "extracted_paragraphs": [
            "",
            "   ",
            None,
            {"text": ""},
            {"text": "   "},
        ]
    }

    with pytest.raises(ValueError, match="no usable transcript lines"):
        build_llm_input_from_transcript(transcript)


def test_compact_mode():
    """Test compact mode joins with spaces instead of newlines."""
    transcript = {
        "extracted_paragraphs": [
            "First paragraph",
            "Second paragraph",
            "Third paragraph",
        ]
    }

    result = build_llm_input_from_transcript(
        transcript,
        include_metadata=False,
        compact=True
    )

    assert result == "First paragraph Second paragraph Third paragraph"
    assert "\n" not in result


def test_compact_mode_with_timestamps():
    """Test compact mode with timestamped paragraphs."""
    transcript = {
        "metadata": {"title": "Test"},
        "extracted_paragraphs": [
            {"start": "0:00", "text": "First"},
            {"start": "0:30", "text": "Second"},
        ]
    }

    result = build_llm_input_from_transcript(transcript, compact=True)

    # Header should still use newlines
    assert "Title: Test" in result
    # But body should be compact
    assert "[0:00] First [0:30] Second" in result


def test_real_world_format():
    """Test with realistic YouTube transcript format."""
    transcript = {
        "metadata": {
            "title": "MCP and Java Apps: Building a Client",
            "id": "HQQavvdrAA0",
            "uploader": "Microsoft Developer",
        },
        "extracted_paragraphs": [
            {"start": "0:00", "end": "0:15", "text": "Welcome to this tutorial"},
            {"start": "0:15", "end": "0:30", "text": "Today we'll learn about MCP clients"},
            {"start": "0:30", "end": "0:45", "text": "Let's get started"},
        ]
    }

    result = build_llm_input_from_transcript(transcript)

    # Check header
    assert result.startswith("Title: MCP and Java Apps: Building a Client\n")
    assert "Video ID: HQQavvdrAA0" in result
    assert "---" in result

    # Check body
    assert "[0:00] Welcome to this tutorial" in result
    assert "[0:15] Today we'll learn about MCP clients" in result
    assert "[0:30] Let's get started" in result

# ============================================================================
# Tests for new build_llm_input() API (not deprecated alias)
# ============================================================================

def test_build_llm_input_happy_path():
    """Test new build_llm_input() function (primary API)."""
    transcript = {
        "metadata": {"title": "Test", "id": "123"},
        "extracted_paragraphs": [
            {"start": "0:00", "text": "First"},
            "Second",
        ]
    }

    # Use new API
    result = build_llm_input(transcript)

    assert "Title: Test" in result
    assert "[0:00] First" in result
    assert "Second" in result


def test_build_llm_input_same_as_legacy():
    """Test that build_llm_input() produces same output as deprecated alias."""
    transcript = {
        "extracted_paragraphs": ["Line 1", "Line 2"]
    }

    result_new = build_llm_input(transcript, include_metadata=False)
    result_legacy = build_llm_input_from_transcript(transcript, include_metadata=False)

    assert result_new == result_legacy


# ============================================================================
# Tests for improved compact mode (readable headers)
# ============================================================================

def test_compact_mode_keeps_header_readable():
    """Test that compact mode keeps metadata header on separate lines."""
    transcript = {
        "metadata": {"title": "My Video", "id": "xyz789"},
        "extracted_paragraphs": [
            "First paragraph",
            "Second paragraph",
        ]
    }

    result = build_llm_input(transcript, compact=True)

    # Header should remain on separate lines (readable)
    assert "Title: My Video\n" in result
    assert "Video ID: xyz789\n" in result
    assert "---\n" in result

    # Body should be space-separated (compact)
    assert "First paragraph Second paragraph" in result


def test_compact_mode_header_and_body_separated():
    """Test that header and body are properly separated in compact mode."""
    transcript = {
        "metadata": {"title": "Test"},
        "extracted_paragraphs": ["Para 1", "Para 2", "Para 3"]
    }

    result = build_llm_input(transcript, compact=True)
    lines = result.split('\n')

    # Should have: Title, ---, body (compact on one line)
    assert len(lines) == 3
    assert lines[0] == "Title: Test"
    assert lines[1] == "---"
    assert lines[2] == "Para 1 Para 2 Para 3"


# ============================================================================
# Tests for metadata-only error case
# ============================================================================

def test_metadata_only_no_body_raises():
    """Test that transcript with only metadata but no body raises error."""
    transcript = {
        "metadata": {"title": "Video Title", "id": "abc123"},
        "extracted_paragraphs": [
            "",  # Empty
            "   ",  # Whitespace only
            None,  # None
        ]
    }

    with pytest.raises(ValueError, match="no usable transcript lines"):
        build_llm_input(transcript)


def test_metadata_and_empty_dicts_raises():
    """Test that transcript with metadata and empty dict items raises error."""
    transcript = {
        "metadata": {"title": "Test"},
        "extracted_paragraphs": [
            {"text": ""},
            {"text": "   "},
            {"start": "0:00", "text": ""},
        ]
    }

    with pytest.raises(ValueError, match="no usable transcript lines"):
        build_llm_input(transcript)


# ============================================================================
# Tests for adapter registration
# ============================================================================

class MockAdapter(TranscriptAdapter):
    """Mock adapter for testing registration."""
    
    def can_handle(self, transcript):
        return "mock_key" in transcript
    
    def to_llm_string(self, transcript, **kwargs):
        return "MOCK OUTPUT"


def test_register_adapter_append():
    """Test registering adapter at end (default)."""
    initial_count = len(list_adapters())
    
    mock = MockAdapter()
    register_adapter(mock)
    
    adapters = list_adapters()
    assert len(adapters) == initial_count + 1
    assert adapters[-1] is mock

    # Clean up
    clear_adapters()
    # Re-register default
    from ..transcript_utils.youtube_adapter import YouTubeTranscriptAdapter
    register_adapter(YouTubeTranscriptAdapter())


def test_register_adapter_priority():
    """Test registering adapter with priority (first position)."""
    clear_adapters()
    
    # Register YouTube first
    from ..transcript_utils.youtube_adapter import YouTubeTranscriptAdapter
    yt = YouTubeTranscriptAdapter()
    register_adapter(yt)
    
    # Register mock with priority 0 (should be first)
    mock = MockAdapter()
    register_adapter(mock, priority=0)
    
    adapters = list_adapters()
    assert adapters[0] is mock
    assert adapters[1] is yt

    # Clean up
    clear_adapters()
    register_adapter(YouTubeTranscriptAdapter())


def test_custom_adapter_used():
    """Test that custom adapter is actually used when it matches."""
    clear_adapters()
    
    # Register only mock adapter
    mock = MockAdapter()
    register_adapter(mock)
    
    transcript = {"mock_key": True, "extracted_paragraphs": ["ignored"]}
    result = build_llm_input(transcript)
    
    assert result == "MOCK OUTPUT"

    # Clean up
    clear_adapters()
    from ..transcript_utils.youtube_adapter import YouTubeTranscriptAdapter
    register_adapter(YouTubeTranscriptAdapter())


def test_list_adapters():
    """Test listing registered adapters."""
    adapters = list_adapters()
    assert isinstance(adapters, list)
    assert len(adapters) > 0
    
    # Should be a copy, not the original
    adapters.clear()
    assert len(list_adapters()) > 0


def test_clear_adapters():
    """Test clearing all adapters."""
    clear_adapters()
    assert len(list_adapters()) == 0
    
    # Clean up - restore default
    from ..transcript_utils.youtube_adapter import YouTubeTranscriptAdapter
    register_adapter(YouTubeTranscriptAdapter())
