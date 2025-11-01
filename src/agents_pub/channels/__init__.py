"""
Publication channels module.

Provides channel catalog management, publication scheduling, and data models
for multi-channel content distribution (GitHub Pages, MS Teams, Viva Engage, etc.).

Example usage:
    >>> from agents_pub.channels import load_channel, load_catalog
    >>> catalog = load_catalog()
    >>> print(f"Found {len(catalog.channels)} channels")
    >>>
    >>> channel = load_channel('my-gh-pages-channel')
    >>> print(f"Publishing to: {channel.metadata.repo}")
"""

from .models import (
    Channel,
    ChannelCatalog,
    ChannelMetadata,
    ChannelSchedule,
    PublicationSchedule,
)
from .catalog import (
    load_catalog,
    load_channel,
    load_schedule,
    save_schedule,
    add_schedule_entry,
    validate_channel_references,
    get_catalog_path,
    get_schedule_path,
)

__all__ = [
    # Models
    'Channel',
    'ChannelCatalog',
    'ChannelMetadata',
    'ChannelSchedule',
    'PublicationSchedule',
    # Catalog functions
    'load_catalog',
    'load_channel',
    'load_schedule',
    'save_schedule',
    'add_schedule_entry',
    'validate_channel_references',
    'get_catalog_path',
    'get_schedule_path',
]
