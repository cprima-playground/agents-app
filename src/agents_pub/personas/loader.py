"""
Persona configuration loader.

This module provides functionality to load persona configurations from JSON files,
with caching and validation support.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

from .models import PersonaConfig


class PersonaLoader:
    """
    Load and manage persona configurations from JSON files.

    This loader reads persona definitions from JSON files and provides
    convenient access to individual personas or collections of personas.
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize loader with configuration file path.

        Args:
            config_path: Path to personas.json file. If None, uses default location
                        at data/agents_pub/personas.json
        """
        if config_path is None:
            # Default to data/agents_pub/personas.json relative to repo root
            repo_root = Path(__file__).parent.parent.parent.parent
            config_path = repo_root / "data" / "agents_pub" / "personas.json"

        self.config_path = Path(config_path)
        self._personas: Dict[str, PersonaConfig] = {}
        self._loaded: bool = False
        self._config_version: Optional[str] = None

    def load_all(self, force_reload: bool = False) -> List[PersonaConfig]:
        """
        Load all persona configurations from the JSON file.

        Args:
            force_reload: If True, reload even if already loaded (clears cache)

        Returns:
            List of PersonaConfig instances

        Raises:
            FileNotFoundError: If the configuration file doesn't exist
            json.JSONDecodeError: If the file contains invalid JSON
            KeyError: If required fields are missing from persona configs
        """
        if self._loaded and not force_reload:
            return list(self._personas.values())

        # Clear cache if force reload
        if force_reload:
            self._personas = {}
            self._loaded = False

        # Load and parse JSON
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Persona configuration file not found: {self.config_path}"
            )

        with open(self.config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Extract version
        self._config_version = data.get('version', 'unknown')

        # Parse each persona
        personas_data = data.get('personas', [])
        if not personas_data:
            raise ValueError("No personas found in configuration file")

        for persona_data in personas_data:
            try:
                persona = PersonaConfig.from_dict(persona_data)
                self._personas[persona.id] = persona
            except (KeyError, ValueError) as e:
                # Add context about which persona failed
                persona_id = persona_data.get('id', 'unknown')
                raise ValueError(
                    f"Failed to load persona '{persona_id}': {e}"
                ) from e

        self._loaded = True
        return list(self._personas.values())

    def get_persona(self, persona_id: str) -> PersonaConfig:
        """
        Get a specific persona by ID.

        Args:
            persona_id: Unique identifier for the persona

        Returns:
            PersonaConfig instance

        Raises:
            ValueError: If persona not found
            FileNotFoundError: If configuration file not loaded yet and doesn't exist
        """
        # Ensure personas are loaded
        if not self._loaded:
            self.load_all()

        if persona_id not in self._personas:
            available = ', '.join(self._personas.keys())
            raise ValueError(
                f"Persona '{persona_id}' not found. "
                f"Available personas: {available}"
            )

        return self._personas[persona_id]

    def list_persona_ids(self) -> List[str]:
        """
        List all available persona IDs.

        Returns:
            List of persona ID strings

        Raises:
            FileNotFoundError: If configuration file not loaded yet and doesn't exist
        """
        if not self._loaded:
            self.load_all()

        return list(self._personas.keys())

    def get_enabled_personas(self) -> List[PersonaConfig]:
        """
        Get all enabled personas.

        Returns:
            List of PersonaConfig instances where enabled=True

        Raises:
            FileNotFoundError: If configuration file not loaded yet and doesn't exist
        """
        if not self._loaded:
            self.load_all()

        return [p for p in self._personas.values() if p.enabled]

    def get_personas_by_priority(self, enabled_only: bool = True) -> List[PersonaConfig]:
        """
        Get personas sorted by priority (lower number = higher priority).

        Args:
            enabled_only: If True, only return enabled personas

        Returns:
            List of PersonaConfig instances sorted by priority

        Raises:
            FileNotFoundError: If configuration file not loaded yet and doesn't exist
        """
        if not self._loaded:
            self.load_all()

        personas = self._personas.values()
        if enabled_only:
            personas = [p for p in personas if p.enabled]

        return sorted(personas, key=lambda p: p.priority)

    def get_config_version(self) -> Optional[str]:
        """
        Get the version of the loaded configuration file.

        Returns:
            Version string or None if not loaded yet
        """
        return self._config_version

    def reload(self) -> List[PersonaConfig]:
        """
        Reload personas from disk, clearing cache.

        Returns:
            List of PersonaConfig instances

        Raises:
            FileNotFoundError: If the configuration file doesn't exist
            json.JSONDecodeError: If the file contains invalid JSON
        """
        return self.load_all(force_reload=True)


def load_personas(config_path: Optional[Path] = None) -> List[PersonaConfig]:
    """
    Convenience function to load all personas.

    Args:
        config_path: Optional path to personas.json file

    Returns:
        List of PersonaConfig instances

    Raises:
        FileNotFoundError: If the configuration file doesn't exist
        json.JSONDecodeError: If the file contains invalid JSON

    Example:
        >>> personas = load_personas()
        >>> for persona in personas:
        ...     print(f"{persona.name}: {persona.description}")
    """
    loader = PersonaLoader(config_path)
    return loader.load_all()
