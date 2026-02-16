"""
Domain configuration loader and validator.

Loads domain-specific configuration from YAML files including entity taxonomies,
topics, questions, citation patterns, and matching logic.
"""

import yaml
from pathlib import Path
from typing import Optional, Dict, List, Any


class DomainConfig:
    """Loads and validates domain configuration from YAML"""

    def __init__(self, config_dict: dict):
        """
        Initialize with configuration dictionary.

        Args:
            config_dict: Parsed YAML configuration
        """
        self.config = config_dict
        self._validate()

    @classmethod
    def load(cls, config_path: str) -> "DomainConfig":
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to YAML configuration file

        Returns:
            DomainConfig instance

        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid YAML
            ValueError: If config structure is invalid
        """
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_file, 'r') as f:
            config_dict = yaml.safe_load(f)

        return cls(config_dict)

    @classmethod
    def get_default(cls) -> "DomainConfig":
        """
        Load default domain configuration.

        Reads domain name from configs/default_domain.txt and loads
        corresponding YAML config from configs/domains/

        Returns:
            DomainConfig instance for default domain

        Raises:
            FileNotFoundError: If default domain file or config doesn't exist
        """
        # Find configs directory relative to this file
        # This file is in python/embeddings/config.py
        # configs is at project root
        project_root = Path(__file__).parent.parent.parent
        default_file = project_root / "configs" / "default_domain.txt"

        if not default_file.exists():
            raise FileNotFoundError(
                f"Default domain file not found: {default_file}. "
                "Create configs/default_domain.txt with domain name."
            )

        domain_name = default_file.read_text().strip()
        config_path = project_root / "configs" / "domains" / f"{domain_name}.yaml"

        if not config_path.exists():
            raise FileNotFoundError(
                f"Config file for domain '{domain_name}' not found: {config_path}"
            )

        return cls.load(str(config_path))

    def _validate(self):
        """
        Validate configuration structure.

        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ['domain', 'entities']
        for field in required_fields:
            if field not in self.config:
                raise ValueError(f"Missing required field: {field}")

        # Validate domain metadata
        domain = self.config['domain']
        domain_required = ['name', 'display_name', 'version']
        for field in domain_required:
            if field not in domain:
                raise ValueError(f"Missing required domain field: {field}")

        # Validate entities is a dictionary
        if not isinstance(self.config['entities'], dict):
            raise ValueError("'entities' must be a dictionary")

    def get_entities(self) -> Dict[str, List[str]]:
        """
        Get entity taxonomy.

        Returns:
            Dictionary mapping entity categories to lists of entity names
        """
        return self.config.get('entities', {})

    def get_topics(self) -> Dict[str, List[str]]:
        """
        Get topic taxonomy.

        Returns:
            Dictionary mapping topic categories to lists of topic names
        """
        return self.config.get('topics', {})

    def get_questions(self) -> List[str]:
        """
        Get common questions for this domain.

        Returns:
            List of question strings
        """
        return self.config.get('questions', [])

    def get_citation_patterns(self) -> Dict[str, Dict[str, Any]]:
        """
        Get citation pattern configuration.

        Returns:
            Dictionary mapping pattern types to configuration dictionaries
            with 'patterns', 'weight', and 'reason' keys
        """
        return self.config.get('citation_patterns', {})

    def get_matching_config(self) -> Dict[str, Any]:
        """
        Get profile matching configuration.

        Returns:
            Dictionary with 'profile_fields' and other matching config
        """
        return self.config.get('matching', {})

    def get_gpt_prompts(self) -> Dict[str, Any]:
        """
        Get GPT prompt configuration.

        Returns:
            Dictionary with 'system_prompt' and 'analysis_instructions'
        """
        return self.config.get('gpt_prompts', {})

    def get_quality_thresholds(self) -> Dict[str, Any]:
        """
        Get quality threshold configuration.

        Returns:
            Dictionary with quality thresholds for various metrics
        """
        return self.config.get('quality', {})

    def get_domain_name(self) -> str:
        """Get machine-readable domain name."""
        return self.config['domain']['name']

    def get_display_name(self) -> str:
        """Get human-readable domain display name."""
        return self.config['domain']['display_name']

    def get_version(self) -> str:
        """Get configuration version."""
        return self.config['domain']['version']

    def to_dict(self) -> dict:
        """
        Get full configuration as dictionary.

        Returns:
            Complete configuration dictionary
        """
        return self.config
