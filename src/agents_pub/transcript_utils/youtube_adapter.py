"""
YouTube transcript adapter.

This adapter handles transcript JSON produced by YouTube ingestion
(via yt-dlp and subxx toolkit).
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from .base_adapter import TranscriptAdapter
from ..models.creative_work import VideoWork, Creator, Publisher, Identifier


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

    def extract_work(self, transcript: Dict[str, Any]) -> VideoWork:
        """
        Extract VideoWork metadata from YouTube transcript JSON.

        Converts yt-dlp metadata to library-standard VideoWork model
        following Dublin Core / Schema.org conventions.

        Args:
            transcript: Dictionary containing YouTube transcript data

        Returns:
            VideoWork instance with normalized metadata

        Raises:
            ValueError: If required metadata fields are missing
        """
        meta = transcript.get("metadata", {})
        if not meta:
            raise ValueError("transcript has no metadata section")

        # Extract creator (uploader)
        creators = []
        uploader_name = meta.get("uploader") or meta.get("channel")
        if uploader_name:
            creators.append(Creator(
                name=uploader_name,
                type="person",  # Could be org, but yt-dlp doesn't distinguish
                url=meta.get("channel_url"),
                identifier=meta.get("channel_id")
            ))

        # Extract channel as publisher
        channel = None
        channel_name = meta.get("channel")
        if channel_name:
            channel = Publisher(
                name=channel_name,
                url=meta.get("channel_url")
            )

        # Extract identifiers
        identifiers = []
        video_id = meta.get("id")
        if video_id:
            identifiers.append(Identifier(scheme="youtube_id", value=video_id))

        webpage_url = meta.get("webpage_url")
        if webpage_url:
            identifiers.append(Identifier(scheme="url", value=webpage_url))

        # Parse upload date (yt-dlp format: "20250729")
        published_date = None
        upload_date_str = meta.get("upload_date")
        if upload_date_str:
            try:
                published_date = datetime.strptime(upload_date_str, "%Y%m%d")
            except (ValueError, TypeError):
                pass

        # Extract tags/subjects
        subjects = []
        if meta.get("tags"):
            subjects.extend(meta["tags"])
        if meta.get("categories"):
            subjects.extend(meta["categories"])

        # Create VideoWork instance
        return VideoWork(
            title=meta.get("title", "Untitled"),
            creators=creators,
            publisher=Publisher(name="YouTube", url="https://www.youtube.com"),
            created_date=published_date,
            published_date=published_date,
            identifiers=identifiers,
            source_url=webpage_url,
            format="video",
            language=meta.get("language", "en"),
            subjects=subjects,
            duration=meta.get("duration"),
            thumbnail_url=meta.get("thumbnail"),
            channel=channel,
            view_count=meta.get("view_count"),
            like_count=meta.get("like_count"),
            extra={
                "description": meta.get("description"),
                "age_limit": meta.get("age_limit"),
                "live_status": meta.get("live_status"),
            }
        )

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

        header_lines: List[str] = []
        body_lines: List[str] = []

        # Build header (only if include_metadata=True)
        if include_metadata:
            meta = transcript.get("metadata", {})
            title = meta.get("title")
            vid = meta.get("id")

            if title:
                header_lines.append(f"Title: {title}")
            if vid:
                header_lines.append(f"Video ID: {vid}")

            # Add separator if we added any metadata
            if header_lines:
                header_lines.append("---")

        # Build body from paragraphs
        for item in raw_paras:
            line = self._normalize_paragraph_item(item)
            if line:
                body_lines.append(line)

        # Ensure we have at least some usable body content
        if not body_lines:
            raise ValueError("no usable transcript lines after normalization")

        # Join header with newlines (always readable), body with chosen separator
        parts = []
        if header_lines:
            parts.append(line_separator.join(header_lines))

        # Use compact mode only for body (keep header readable)
        body_separator = " " if compact else line_separator
        parts.append(body_separator.join(body_lines))

        return line_separator.join(parts)
