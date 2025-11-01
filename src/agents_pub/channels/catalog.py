"""
Channel catalog and schedule loading functions.

Provides utilities to load channel definitions and publication schedules
from YAML configuration files.
"""

import logging
from pathlib import Path
from typing import Optional

import yaml

from .models import Channel, ChannelCatalog, PublicationSchedule, ChannelSchedule

logger = logging.getLogger(__name__)


def get_catalog_path() -> Path:
    """
    Get the path to the channel catalog YAML file.

    Returns:
        Path to data/channels/catalog.yaml
    """
    # Find project root (contains pyproject.toml or .git)
    current = Path.cwd()
    while current != current.parent:
        if (current / 'pyproject.toml').exists() or (current / '.git').exists():
            return current / 'data' / 'channels' / 'catalog.yaml'
        current = current.parent

    # Fallback to relative path from current directory
    return Path('data/channels/catalog.yaml')


def get_schedule_path() -> Path:
    """
    Get the path to the publication schedule YAML file.

    Returns:
        Path to data/channels/schedule.yaml
    """
    # Find project root (contains pyproject.toml or .git)
    current = Path.cwd()
    while current != current.parent:
        if (current / 'pyproject.toml').exists() or (current / '.git').exists():
            return current / 'data' / 'channels' / 'schedule.yaml'
        current = current.parent

    # Fallback to relative path from current directory
    return Path('data/channels/schedule.yaml')


def load_catalog(catalog_path: Optional[Path] = None) -> ChannelCatalog:
    """
    Load channel catalog from YAML file.

    Args:
        catalog_path: Optional path to catalog.yaml (uses default if None)

    Returns:
        ChannelCatalog instance with all channel definitions

    Raises:
        FileNotFoundError: If catalog file doesn't exist
        yaml.YAMLError: If YAML parsing fails
        KeyError: If required fields are missing
    """
    if catalog_path is None:
        catalog_path = get_catalog_path()

    if not catalog_path.exists():
        raise FileNotFoundError(f"Channel catalog not found: {catalog_path}")

    logger.debug(f"Loading channel catalog from {catalog_path}")

    with open(catalog_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    if data is None:
        data = {'channels': []}

    catalog = ChannelCatalog.from_dict(data)
    logger.info(f"Loaded {len(catalog.channels)} channels from catalog")

    return catalog


def load_channel(channel_id: str, catalog_path: Optional[Path] = None) -> Channel:
    """
    Load a specific channel by ID from the catalog.

    Args:
        channel_id: The channel identifier to load
        catalog_path: Optional path to catalog.yaml (uses default if None)

    Returns:
        Channel instance

    Raises:
        FileNotFoundError: If catalog file doesn't exist
        ValueError: If channel ID not found in catalog
        yaml.YAMLError: If YAML parsing fails
    """
    catalog = load_catalog(catalog_path)
    channel = catalog.get_channel(channel_id)

    if channel is None:
        available_ids = [c.id for c in catalog.channels]
        raise ValueError(
            f"Channel '{channel_id}' not found in catalog. "
            f"Available channels: {', '.join(available_ids)}"
        )

    return channel


def load_schedule(schedule_path: Optional[Path] = None) -> PublicationSchedule:
    """
    Load publication schedule from YAML file.

    Args:
        schedule_path: Optional path to schedule.yaml (uses default if None)

    Returns:
        PublicationSchedule instance with all schedule entries

    Raises:
        FileNotFoundError: If schedule file doesn't exist
        yaml.YAMLError: If YAML parsing fails
    """
    if schedule_path is None:
        schedule_path = get_schedule_path()

    if not schedule_path.exists():
        raise FileNotFoundError(f"Publication schedule not found: {schedule_path}")

    logger.debug(f"Loading publication schedule from {schedule_path}")

    with open(schedule_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    if data is None:
        data = {'entries': []}

    schedule = PublicationSchedule.from_dict(data)
    logger.info(f"Loaded {len(schedule.entries)} schedule entries")

    return schedule


def save_schedule(
    schedule: PublicationSchedule,
    schedule_path: Optional[Path] = None
) -> None:
    """
    Save publication schedule to YAML file.

    Args:
        schedule: PublicationSchedule instance to save
        schedule_path: Optional path to schedule.yaml (uses default if None)

    Raises:
        IOError: If file cannot be written
    """
    if schedule_path is None:
        schedule_path = get_schedule_path()

    logger.debug(f"Saving publication schedule to {schedule_path}")

    # Ensure parent directory exists
    schedule_path.parent.mkdir(parents=True, exist_ok=True)

    # Convert to dict for YAML serialization
    data = {
        'entries': [entry.to_dict() for entry in schedule.entries]
    }

    with open(schedule_path, 'w', encoding='utf-8') as f:
        yaml.safe_dump(data, f, default_flow_style=False, sort_keys=False)

    logger.info(f"Saved {len(schedule.entries)} schedule entries to {schedule_path}")


def add_schedule_entry(
    entry: ChannelSchedule,
    schedule_path: Optional[Path] = None
) -> None:
    """
    Add a new entry to the publication schedule.

    Args:
        entry: ChannelSchedule entry to add
        schedule_path: Optional path to schedule.yaml (uses default if None)

    Raises:
        FileNotFoundError: If schedule file doesn't exist
        IOError: If file cannot be written
    """
    schedule = load_schedule(schedule_path)
    schedule.entries.append(entry)
    save_schedule(schedule, schedule_path)
    logger.info(f"Added schedule entry for channel '{entry.channel}'")


def validate_channel_references(schedule_path: Optional[Path] = None) -> bool:
    """
    Validate that all channel references in schedule exist in catalog.

    Args:
        schedule_path: Optional path to schedule.yaml (uses default if None)

    Returns:
        True if all references are valid, False otherwise
    """
    try:
        catalog = load_catalog()
        schedule = load_schedule(schedule_path)

        channel_ids = {c.id for c in catalog.channels}
        invalid_refs = []

        for entry in schedule.entries:
            if entry.channel not in channel_ids:
                invalid_refs.append(entry.channel)

        if invalid_refs:
            logger.error(
                f"Invalid channel references in schedule: {', '.join(set(invalid_refs))}"
            )
            return False

        logger.info("All channel references in schedule are valid")
        return True

    except Exception as e:
        logger.error(f"Failed to validate channel references: {e}")
        return False
