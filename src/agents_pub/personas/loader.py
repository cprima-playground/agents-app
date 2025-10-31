"""
Persona configuration loader.

This module provides functionality to load persona configurations from JSON files,
with caching, validation, and inheritance support.
"""

import json
import logging
from copy import deepcopy
from pathlib import Path
from typing import Dict, List, Optional

try:
    # Python 3.9+
    from importlib.resources import files
except ImportError:
    # Python 3.7-3.8 fallback
    from importlib_resources import files  # type: ignore

import jsonschema

from .models import PersonaConfig

logger = logging.getLogger(__name__)


class PersonaLoader:
    """
    Load and manage persona configurations from JSON files.

    This loader reads persona definitions from JSON files, validates them against
    the JSON Schema, and resolves inheritance chains. Supports both package-bundled
    data and external configuration files.
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize loader with configuration file path.

        Args:
            config_path: Path to personas.json file. If None, uses bundled package data
                        at agents_pub.data/personas.json (portable across installations)
        """
        self.config_path = config_path
        self._personas: Dict[str, PersonaConfig] = {}
        self._loaded: bool = False
        self._config_version: Optional[str] = None
        self._schema: Optional[Dict] = None

    def _load_bundled_file(self, filename: str) -> Dict:
        """
        Load a JSON file from package data using importlib.resources.

        Args:
            filename: Name of the JSON file (e.g., 'personas.json')

        Returns:
            Parsed JSON data

        Raises:
            FileNotFoundError: If the file doesn't exist in package data
            json.JSONDecodeError: If the file contains invalid JSON
        """
        try:
            # Use importlib.resources.files() for portable package data access
            data_files = files('agents_pub.data')
            file_path = data_files / filename

            # Read the file content
            content = file_path.read_text(encoding='utf-8')
            return json.loads(content)

        except (FileNotFoundError, ModuleNotFoundError) as e:
            raise FileNotFoundError(
                f"Package data file '{filename}' not found. "
                f"Ensure data files are included in package installation."
            ) from e

    def _load_schema(self) -> Dict:
        """
        Load the JSON Schema for persona validation.

        Returns:
            Parsed JSON Schema

        Raises:
            FileNotFoundError: If schema file not found
        """
        if self._schema is not None:
            return self._schema

        logger.debug("Loading persona JSON Schema")
        self._schema = self._load_bundled_file('persona_schema.json')
        return self._schema

    def _validate_config(self, data: Dict) -> None:
        """
        Validate configuration data against JSON Schema.

        Args:
            data: Configuration data to validate

        Raises:
            jsonschema.ValidationError: If data doesn't match schema
            jsonschema.SchemaError: If the schema itself is invalid
        """
        schema = self._load_schema()

        try:
            jsonschema.validate(instance=data, schema=schema)
            logger.debug("Configuration passed JSON Schema validation")

        except jsonschema.ValidationError as e:
            # Provide helpful error message with path to problem
            path = " -> ".join(str(p) for p in e.absolute_path)
            raise ValueError(
                f"Configuration validation failed at {path}: {e.message}"
            ) from e

        except jsonschema.SchemaError as e:
            raise ValueError(
                f"Persona schema file is invalid: {e.message}"
            ) from e

    def _resolve_inheritance(
        self,
        personas_data: List[Dict],
    ) -> List[Dict]:
        """
        Resolve persona inheritance chains.

        Processes inherit_from field to merge base persona properties with derived persona.
        Inheritance is shallow merge: derived persona fields override base fields completely.

        Args:
            personas_data: List of raw persona dictionaries

        Returns:
            List of persona dictionaries with inheritance resolved

        Raises:
            ValueError: If inheritance chain is invalid (missing base, circular reference)

        Example:
            Base persona "base_dev" with {"priority": 10, "tasks": ["keypoints"]}
            Derived persona with {"inherit_from": "base_dev", "priority": 5}
            Result: {"priority": 5, "tasks": ["keypoints"], ...}
        """
        # Build index by ID
        personas_by_id: Dict[str, Dict] = {}
        for persona_data in personas_data:
            persona_id = persona_data.get('id')
            if not persona_id:
                raise ValueError("Persona missing required 'id' field")

            if persona_id in personas_by_id:
                logger.warning(
                    f"Duplicate persona ID '{persona_id}' found. "
                    f"Later definition will override earlier one."
                )

            personas_by_id[persona_id] = persona_data

        # Resolve inheritance for each persona
        resolved: Dict[str, Dict] = {}

        def resolve_persona(persona_id: str, chain: List[str]) -> Dict:
            """Recursively resolve a persona's inheritance."""
            # Check for circular reference
            if persona_id in chain:
                cycle = " -> ".join(chain + [persona_id])
                raise ValueError(
                    f"Circular inheritance detected: {cycle}"
                )

            # Return if already resolved
            if persona_id in resolved:
                return resolved[persona_id]

            # Get raw persona data
            if persona_id not in personas_by_id:
                raise ValueError(
                    f"Persona '{persona_id}' referenced in inherit_from not found. "
                    f"Available: {', '.join(personas_by_id.keys())}"
                )

            persona_data = deepcopy(personas_by_id[persona_id])
            inherit_from = persona_data.get('inherit_from')

            if inherit_from:
                # Resolve base persona first (recursive)
                base_data = resolve_persona(inherit_from, chain + [persona_id])

                # Deep merge base into current
                def deep_merge(base: Dict, override: Dict) -> Dict:
                    """Recursively merge override dict into base dict."""
                    result = deepcopy(base)

                    for key, value in override.items():
                        if key == 'inherit_from':
                            continue  # Skip inherit_from field

                        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                            # Recursively merge nested dicts
                            result[key] = deep_merge(result[key], value)
                        else:
                            # Override value (for primitives, lists, or new keys)
                            result[key] = deepcopy(value)

                    return result

                persona_data = deep_merge(base_data, persona_data)

                logger.debug(
                    f"Persona '{persona_id}' inherits from '{inherit_from}'"
                )

            # Remove inherit_from field (no longer needed)
            persona_data.pop('inherit_from', None)

            resolved[persona_id] = persona_data
            return persona_data

        # Resolve all personas
        for persona_id in personas_by_id.keys():
            if persona_id not in resolved:
                resolve_persona(persona_id, [])

        return list(resolved.values())

    def load_all(self, force_reload: bool = False) -> List[PersonaConfig]:
        """
        Load all persona configurations with validation and inheritance resolution.

        Args:
            force_reload: If True, reload even if already loaded (clears cache)

        Returns:
            List of PersonaConfig instances

        Raises:
            FileNotFoundError: If the configuration file doesn't exist
            json.JSONDecodeError: If the file contains invalid JSON
            ValueError: If validation fails or inheritance is invalid
            KeyError: If required fields are missing from persona configs
        """
        if self._loaded and not force_reload:
            return list(self._personas.values())

        # Clear cache if force reload
        if force_reload:
            self._personas = {}
            self._loaded = False

        # Load configuration data
        if self.config_path is not None:
            # Load from explicit path
            config_path = Path(self.config_path)
            if not config_path.exists():
                raise FileNotFoundError(
                    f"Persona configuration file not found: {config_path}"
                )

            logger.info(f"Loading personas from {config_path}")
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            # Load from bundled package data
            logger.info("Loading personas from bundled package data")
            data = self._load_bundled_file('personas.json')

        # Extract version
        self._config_version = data.get('version', 'unknown')

        # Get personas list
        personas_data = data.get('personas', [])
        if not personas_data:
            raise ValueError("No personas found in configuration file")

        # Resolve inheritance BEFORE validation
        # (inherited personas may not have all required fields before resolution)
        try:
            personas_data = self._resolve_inheritance(personas_data)
            logger.debug(f"Resolved inheritance for {len(personas_data)} personas")

        except ValueError as e:
            raise ValueError(f"Inheritance resolution failed: {e}") from e

        # Validate against schema AFTER inheritance resolution
        resolved_data = {"version": self._config_version, "personas": personas_data}
        self._validate_config(resolved_data)

        # Parse each persona into PersonaConfig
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
        logger.info(f"Loaded {len(self._personas)} personas (version {self._config_version})")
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
    Convenience function to load all personas with validation and inheritance.

    Args:
        config_path: Optional path to personas.json file. If None, uses bundled
                     package data (recommended for portability)

    Returns:
        List of PersonaConfig instances

    Raises:
        FileNotFoundError: If the configuration file doesn't exist
        json.JSONDecodeError: If the file contains invalid JSON
        ValueError: If validation or inheritance resolution fails

    Example:
        >>> # Load from bundled package data (recommended)
        >>> personas = load_personas()
        >>> for persona in personas:
        ...     print(f"{persona.name}: {persona.description}")
        >>>
        >>> # Load from custom path
        >>> from pathlib import Path
        >>> custom_personas = load_personas(Path("./my_personas.json"))
    """
    loader = PersonaLoader(config_path)
    return loader.load_all()
