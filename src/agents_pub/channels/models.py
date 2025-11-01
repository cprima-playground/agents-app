"""
Data models for publication channel system.

These models represent channel configurations and publication schedules
loaded from YAML files, providing type-safe access to publishing settings.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Literal


@dataclass
class ChannelMetadata:
    """Metadata specific to channel type (e.g., GitHub Pages config)."""
    repo: str
    branch: str = "gh-pages"
    pages_dir: str = "docs"
    staging_dir: str = "build/docs"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChannelMetadata':
        """Create ChannelMetadata from dictionary."""
        return cls(
            repo=data['repo'],
            branch=data.get('branch', 'gh-pages'),
            pages_dir=data.get('pages_dir', 'docs'),
            staging_dir=data.get('staging_dir', 'build/docs')
        )


@dataclass
class Channel:
    """
    Publication channel configuration.

    Represents a target destination for publishing content (GitHub Pages,
    MS Teams, Viva Engage, etc.) with associated metadata and settings.
    """
    id: str
    label: str
    type: Literal["github-pages", "teams", "viva", "github"]
    owner: str
    metadata: ChannelMetadata
    enabled: bool = True
    description: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Channel':
        """
        Create Channel from dictionary (loaded from YAML).

        Args:
            data: Dictionary containing channel configuration

        Returns:
            Channel instance

        Raises:
            KeyError: If required fields are missing
            ValueError: If field values are invalid
        """
        # Parse metadata
        metadata_data = data['metadata']
        metadata = ChannelMetadata.from_dict(metadata_data)

        return cls(
            id=data['id'],
            label=data['label'],
            type=data['type'],
            owner=data['owner'],
            metadata=metadata,
            enabled=data.get('enabled', True),
            description=data.get('description')
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for YAML serialization."""
        result = {
            'id': self.id,
            'label': self.label,
            'type': self.type,
            'owner': self.owner,
            'metadata': {
                'repo': self.metadata.repo,
                'branch': self.metadata.branch,
                'pages_dir': self.metadata.pages_dir,
                'staging_dir': self.metadata.staging_dir,
            },
            'enabled': self.enabled,
        }

        if self.description:
            result['description'] = self.description

        return result


@dataclass
class ChannelSchedule:
    """
    Publication schedule entry for a channel.

    Tracks planned, in-progress, shipped, or cancelled publications
    with timestamps, source paths, and notes.
    """
    channel: str
    status: Literal["planned", "in-progress", "shipped", "cancelled"]
    publication_id: Optional[str] = None
    summary_path: Optional[str] = None
    transcript_source: Optional[str] = None
    persona_ids: List[str] = field(default_factory=list)
    window_start: Optional[str] = None
    window_end: Optional[str] = None
    published_at: Optional[str] = None
    notes: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChannelSchedule':
        """
        Create ChannelSchedule from dictionary (loaded from YAML).

        Args:
            data: Dictionary containing schedule entry

        Returns:
            ChannelSchedule instance
        """
        return cls(
            channel=data['channel'],
            status=data['status'],
            publication_id=data.get('publication_id'),
            summary_path=data.get('summary_path'),
            transcript_source=data.get('transcript_source'),
            persona_ids=data.get('persona_ids', []),
            window_start=data.get('window_start'),
            window_end=data.get('window_end'),
            published_at=data.get('published_at'),
            notes=data.get('notes')
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for YAML serialization."""
        result = {
            'channel': self.channel,
            'status': self.status,
        }

        # Add optional fields if present
        if self.publication_id:
            result['publication_id'] = self.publication_id
        if self.summary_path:
            result['summary_path'] = self.summary_path
        if self.transcript_source:
            result['transcript_source'] = self.transcript_source
        if self.persona_ids:
            result['persona_ids'] = self.persona_ids
        if self.window_start:
            result['window_start'] = self.window_start
        if self.window_end:
            result['window_end'] = self.window_end
        if self.published_at:
            result['published_at'] = self.published_at
        if self.notes:
            result['notes'] = self.notes

        return result


@dataclass
class ChannelCatalog:
    """
    Complete catalog of publication channels.

    Contains all channel definitions loaded from catalog.yaml.
    """
    channels: List[Channel]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChannelCatalog':
        """
        Create ChannelCatalog from dictionary (loaded from YAML).

        Args:
            data: Dictionary containing catalog data (must have 'channels' key)

        Returns:
            ChannelCatalog instance
        """
        channels = [Channel.from_dict(c) for c in data.get('channels', [])]
        return cls(channels=channels)

    def get_channel(self, channel_id: str) -> Optional[Channel]:
        """Get channel by ID."""
        for channel in self.channels:
            if channel.id == channel_id:
                return channel
        return None

    def list_enabled_channels(self) -> List[Channel]:
        """Get list of enabled channels."""
        return [c for c in self.channels if c.enabled]


@dataclass
class PublicationSchedule:
    """
    Complete publication schedule log.

    Contains all schedule entries loaded from schedule.yaml.
    """
    entries: List[ChannelSchedule]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PublicationSchedule':
        """
        Create PublicationSchedule from dictionary (loaded from YAML).

        Args:
            data: Dictionary containing schedule data (must have 'entries' key)

        Returns:
            PublicationSchedule instance
        """
        entries = [ChannelSchedule.from_dict(e) for e in data.get('entries', [])]
        return cls(entries=entries)

    def get_entries_for_channel(self, channel_id: str) -> List[ChannelSchedule]:
        """Get all schedule entries for a specific channel."""
        return [e for e in self.entries if e.channel == channel_id]

    def get_shipped_entries(self) -> List[ChannelSchedule]:
        """Get all shipped publications."""
        return [e for e in self.entries if e.status == "shipped"]

    def get_planned_entries(self) -> List[ChannelSchedule]:
        """Get all planned publications."""
        return [e for e in self.entries if e.status == "planned"]
