"""
Data models for agents-pub.

This package contains Pydantic models for content representation,
following library science metadata standards (Dublin Core, Schema.org).
"""

from .creative_work import (
    Creator,
    Publisher,
    Identifier,
    CreativeWork,
    VideoWork,
    ArticleWork,
    ContentDocument,
    Citation,
)

__all__ = [
    "Creator",
    "Publisher",
    "Identifier",
    "CreativeWork",
    "VideoWork",
    "ArticleWork",
    "ContentDocument",
    "Citation",
]
