"""
YouTube transcript adapter.

This adapter handles transcript JSON produced by YouTube ingestion
(via yt-dlp and subxx toolkit).
"""

from typing import Any, Dict, List, Optional

from .base_adapter import TranscriptAdapter


class YouTubeTranscriptAdapter(TranscriptAdapter):
    """
    Adapter for YouTube ingestion output.

    Expected structure:
      - transcript["metadata"]["title"] (optional)
      - transcript["metadata"]["id"] (optional)
      - transcript["extracted_paragraphs"] (required)
      - transcript["formats"] (present but ignored)
    """

    def can_handle(self, transcript: Dict[str, Any]) -> bool:
        """
        Check if this looks like YouTube ingestion output.

        We look for the extracted_paragraphs key, which is the primary
        indicator of our ingestion format. This is currently the default
        adapter, so it acts as a fallback.
        """
        return "extracted_paragraphs" in transcript

    def _normalize_paragraph_item(self, item: Any) -> Optional[str]:
        """
        Normalize a single paragraph item to a formatted string.

        Handles two shapes:
        - String: returned as-is (stripped)
        - Dict: extracts text and optionally prepends timestamp

        Args:
            item: Either a string or dict with text/timestamp fields

        Returns:
            Formatted string with optional timestamp, or None if invalid
        """
        if item is None:
            return None

        # Case 1: already a string
        if isinstance(item, str):
            return item.strip() or None

        # Case 2: dict-like
        if isinstance(item, dict):
            text = item.get("text") or item.get("content") or ""
            text = text.strip()
            if not text:
                return None

            # Try to get timestamp (prefer 'start' over 'timestamp')
            ts = item.get("start") or item.get("timestamp")
            if ts is not None:
                # Guard against non-string timestamp values
                ts_str = str(ts)
                return f"[{ts_str}] {text}"
            return text

        # Unknown type
        return None

    def to_llm_string(
        self,
        transcript: Dict[str, Any],
        *,
        include_metadata: bool = True,
        line_separator: str = "\n",
        compact: bool = False
    ) -> str:
        """
        Convert YouTube transcript JSON to LLM-ready string.

        Args:
            transcript: Dictionary containing YouTube transcript data
            include_metadata: Whether to include title/video ID header
            line_separator: String to join lines (default: newline)
            compact: If True, join paragraphs with spaces instead of newlines

        Returns:
            A single string:
                <optional header>
                [00:00] first paragraph
                [00:10] second paragraph
                ...

        Raises:
            ValueError: If transcript has no extracted_paragraphs or no usable content
        """
        # Validate required key exists
        if "extracted_paragraphs" not in transcript:
            raise ValueError("transcript has no extracted_paragraphs")

        raw_paras = transcript["extracted_paragraphs"]
        if not raw_paras:
            raise ValueError("transcript has empty extracted_paragraphs")

        lines: List[str] = []

        # Build header (only if include_metadata=True)
        if include_metadata:
            meta = transcript.get("metadata", {})
            title = meta.get("title")
            vid = meta.get("id")

            if title:
                lines.append(f"Title: {title}")
            if vid:
                lines.append(f"Video ID: {vid}")

            # Add separator if we added any metadata
            if lines:
                lines.append("---")

        # Build body from paragraphs
        for item in raw_paras:
            line = self._normalize_paragraph_item(item)
            if line:
                lines.append(line)

        # Ensure we have at least some content
        if not lines:
            raise ValueError("no usable transcript lines after normalization")

        # Use compact mode if requested (single spaces instead of newlines)
        separator = " " if compact else line_separator
        return separator.join(lines)
