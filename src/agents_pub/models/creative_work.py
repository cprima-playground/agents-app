"""
Content metamodel based on library science standards (Dublin Core, Schema.org).

This module defines a generic content representation that works across
different source types: YouTube videos, blog articles, podcasts, documentation, etc.

The design follows established metadata standards:
- Dublin Core Elements (title, creator, publisher, date, format, etc.)
- Schema.org CreativeWork hierarchy
- Library cataloging principles

This allows agents-pub to treat all content uniformly regardless of source.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, HttpUrl


class Creator(BaseModel):
    """
    Person or organization that created or contributed to the work.

    Maps to Dublin Core 'creator' and Schema.org 'author'/'creator'.
    """
    name: str = Field(..., description="Display name of the creator")
    type: Literal["person", "organization"] = Field(
        default="person",
        description="Type of creator entity"
    )
    url: Optional[HttpUrl] = Field(
        default=None,
        description="URL to creator's profile or homepage"
    )
    identifier: Optional[str] = Field(
        default=None,
        description="Platform-specific identifier (channel ID, author ID, etc.)"
    )


class Publisher(BaseModel):
    """
    Entity responsible for making the work available.

    Maps to Dublin Core 'publisher' and Schema.org 'publisher'.
    For YouTube: the platform itself
    For blogs: the blog site/publication
    """
    name: str = Field(..., description="Name of the publisher")
    url: Optional[HttpUrl] = Field(
        default=None,
        description="URL to publisher's homepage"
    )


class Identifier(BaseModel):
    """
    External identifier for the work (DOI, ISBN, video ID, URL, etc.).

    Maps to Dublin Core 'identifier'.
    Allows multiple identification schemes for cross-referencing.
    """
    scheme: str = Field(
        ...,
        description="Identification scheme (e.g., 'youtube_id', 'doi', 'isbn', 'url')"
    )
    value: str = Field(..., description="The identifier value")


class CreativeWork(BaseModel):
    """
    Base model for any creative work, following Dublin Core and Schema.org.

    This is the core metadata model used across all content types in agents-pub.
    It provides a standardized vocabulary for cataloging and retrieving content.

    Design principles:
    - Source-agnostic: Works for videos, articles, podcasts, docs, etc.
    - Standards-based: Uses established library science terminology
    - Extensible: Can be subclassed for format-specific metadata
    - Validation-ready: Pydantic ensures data quality
    """

    # Core identification (Dublin Core: title, creator, publisher, date)
    title: str = Field(..., description="Title of the work")
    creators: List[Creator] = Field(
        default_factory=list,
        description="Authors, uploaders, or other creators"
    )
    publisher: Optional[Publisher] = Field(
        default=None,
        description="Entity that published/distributed the work"
    )

    # Dates (Dublin Core: date)
    created_date: Optional[datetime] = Field(
        default=None,
        description="When the work was created"
    )
    published_date: Optional[datetime] = Field(
        default=None,
        description="When the work was published/released"
    )
    modified_date: Optional[datetime] = Field(
        default=None,
        description="When the work was last modified"
    )

    # Identification (Dublin Core: identifier, source)
    identifiers: List[Identifier] = Field(
        default_factory=list,
        description="External identifiers (DOI, ISBN, video ID, etc.)"
    )
    source_url: Optional[HttpUrl] = Field(
        default=None,
        description="Canonical URL for accessing the work"
    )

    # Classification (Dublin Core: format, type, subject, language)
    format: str = Field(
        ...,
        description="Format of the work (video, article, podcast, documentation)"
    )
    media_type: Optional[str] = Field(
        default=None,
        description="MIME type (e.g., 'video/mp4', 'text/html')"
    )
    language: str = Field(
        default="en",
        description="Primary language (ISO 639-1 code)"
    )
    subjects: List[str] = Field(
        default_factory=list,
        description="Keywords, tags, or subject classifications"
    )

    # Content characteristics
    duration: Optional[int] = Field(
        default=None,
        description="Duration in seconds (for time-based media)"
    )
    word_count: Optional[int] = Field(
        default=None,
        description="Word count (for text-based content)"
    )

    # Rights management (Dublin Core: rights)
    license: Optional[str] = Field(
        default=None,
        description="License identifier (e.g., 'CC-BY-4.0', 'MIT')"
    )
    rights: Optional[str] = Field(
        default=None,
        description="Rights statement or copyright notice"
    )

    # Access and presentation
    thumbnail_url: Optional[HttpUrl] = Field(
        default=None,
        description="URL to thumbnail or preview image"
    )

    # Extensibility
    extra: Dict[str, Any] = Field(
        default_factory=dict,
        description="Format-specific metadata not covered by standard fields"
    )


class VideoWork(CreativeWork):
    """
    Video-specific extension of CreativeWork.

    Adds YouTube-specific metadata like channel, view count, etc.
    """
    format: Literal["video"] = Field(
        default="video",
        description="Fixed format type for videos"
    )
    channel: Optional[Publisher] = Field(
        default=None,
        description="YouTube channel or video platform account"
    )
    view_count: Optional[int] = Field(
        default=None,
        description="Number of views (if available)"
    )
    like_count: Optional[int] = Field(
        default=None,
        description="Number of likes (if available)"
    )


class ArticleWork(CreativeWork):
    """
    Article/blog-specific extension of CreativeWork.

    Adds blog/publication-specific metadata.
    """
    format: Literal["article"] = Field(
        default="article",
        description="Fixed format type for articles"
    )
    publication: Optional[Publisher] = Field(
        default=None,
        description="Blog site, magazine, or publication venue"
    )
    section: Optional[str] = Field(
        default=None,
        description="Section or category within publication"
    )


class Citation(BaseModel):
    """
    Reference or citation extracted from the content.

    Used for tracking sources mentioned in transcripts or articles.
    """
    text: str = Field(..., description="The citation text")
    url: Optional[HttpUrl] = Field(
        default=None,
        description="URL to the cited resource"
    )
    context: Optional[str] = Field(
        default=None,
        description="Context where citation appeared"
    )


class ContentDocument(BaseModel):
    """
    Complete content document with metadata + extracted text.

    This is the standardized representation used throughout agents-pub:
    - Adapters convert raw formats → ContentDocument
    - Summarizers process ContentDocument → Summaries
    - Renderers display ContentDocument metadata

    Design:
    - work: Cataloging metadata (source-agnostic)
    - paragraphs: Normalized content for LLM processing
    - citations: Extracted references (optional)
    - raw: Original source data (optional, for debugging)
    """
    work: CreativeWork = Field(
        ...,
        description="Metadata about the creative work"
    )
    paragraphs: List[str] = Field(
        ...,
        description="Content broken into paragraphs for LLM processing"
    )
    citations: Optional[List[Citation]] = Field(
        default=None,
        description="Citations or references extracted from content"
    )
    raw: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Original raw data (for debugging/reference)"
    )
