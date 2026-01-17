"""Configuration management for Product Ideas CLI."""

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class RedditConfig(BaseModel):
    """Reddit scraping configuration."""

    subreddits: list[str] = Field(
        default_factory=lambda: [
            "SideProject",
            "startups",
            "Entrepreneur",
            "AppIdeas",
            "productivity",
        ]
    )


class TwitterConfig(BaseModel):
    """Twitter/X scraping configuration."""

    nitter_instances: list[str] = Field(
        default_factory=lambda: [
            "xcancel.com",
            "nitter.poast.org",
        ]
    )


class ProductHuntConfig(BaseModel):
    """ProductHunt scraping configuration."""

    categories: list[str] = Field(
        default_factory=lambda: [
            "productivity",
            "developer-tools",
            "design-tools",
            "lifestyle",
        ]
    )


class HackerNewsConfig(BaseModel):
    """HackerNews scraping configuration."""

    min_points: int = 5


class PerplexityConfig(BaseModel):
    """Perplexity scraping configuration."""

    queries_per_run: int = Field(default=5, ge=1, le=10)
    query_templates: Optional[list[str]] = None  # Custom templates override defaults
    enabled: bool = True  # Can be disabled even if API key is set

    @classmethod
    def validate_templates(cls, templates: Optional[list[str]]) -> list[str]:
        """Validate that custom templates contain {focus} placeholder.

        Args:
            templates: List of query templates to validate.

        Returns:
            List of validation error messages (empty if valid).
        """
        if not templates:
            return []

        errors = []
        for i, template in enumerate(templates):
            if "{focus}" not in template:
                errors.append(
                    f"Query template {i + 1} must contain {{focus}} placeholder: '{template}'"
                )
        return errors


class ScrapingConfig(BaseModel):
    """Scraping configuration."""

    days_back: int = 90
    rate_limit_seconds: float = 2.0
    max_items_per_source: int = 500
    reddit: RedditConfig = Field(default_factory=RedditConfig)
    twitter: TwitterConfig = Field(default_factory=TwitterConfig)
    producthunt: ProductHuntConfig = Field(default_factory=ProductHuntConfig)
    hackernews: HackerNewsConfig = Field(default_factory=HackerNewsConfig)
    perplexity: PerplexityConfig = Field(default_factory=PerplexityConfig)


class FocusPreset(BaseModel):
    """A named, reusable focus configuration for discovery analysis."""

    name: str = Field(..., min_length=1, max_length=50)
    description: str = Field(..., min_length=1, max_length=200)
    focus_context: str = Field(..., min_length=1, max_length=1000)


# Built-in presets that ship with the tool (immutable)
BUILTIN_PRESETS: dict[str, FocusPreset] = {
    "dev-tools": FocusPreset(
        name="dev-tools",
        description="Developer tools and technical products",
        focus_context="Focus on developer tools, APIs, SDKs, CLI tools, libraries, and technical infrastructure. Target users are software developers and technical teams.",
    ),
    "consumer-lifestyle": FocusPreset(
        name="consumer-lifestyle",
        description="Mobile/web apps for daily life",
        focus_context="Focus on mobile and web apps for entertainment, hobbies, fitness, social activities, and daily life enhancement. Target users are everyday consumers looking for useful or enjoyable apps.",
    ),
    "group-coordination": FocusPreset(
        name="group-coordination",
        description="Tools for group activities",
        focus_context="Focus on tools that help groups of people coordinate shared activities, events, schedules, and collaborative tasks. Target users are friends, families, teams, or communities doing things together.",
    ),
    "everyday-problems": FocusPreset(
        name="everyday-problems",
        description="Apps solving daily challenges",
        focus_context="Focus on apps solving common daily challenges: household management, personal organization, errands, budgeting, and life admin. Target users are busy individuals seeking practical solutions.",
    ),
}


class AnalysisConfig(BaseModel):
    """Analysis pipeline configuration."""

    model: str = "claude-sonnet-4-20250514"
    batch_size: int = 30
    validation_passes: int = 1
    focus: Optional[str] = Field(default=None, description="Custom focus description (free-form)")
    focus_preset: Optional[str] = Field(default=None, description="Preset name to use")
    presets: dict[str, FocusPreset] = Field(default_factory=dict, description="User-defined presets")


class OutputConfig(BaseModel):
    """Output configuration."""

    directory: str = "./output"
    template_path: str = "./templates/proposal.md"


class DatabaseConfig(BaseModel):
    """Database configuration."""

    path: str = "~/.product-ideas/data.db"


class AppConfig(BaseModel):
    """Full application configuration."""

    scraping: ScrapingConfig = Field(default_factory=ScrapingConfig)
    analysis: AnalysisConfig = Field(default_factory=AnalysisConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)


class EnvSettings(BaseSettings):
    """Environment variable settings (credentials)."""

    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    perplexity_api_key: Optional[str] = Field(default=None, alias="PERPLEXITY_API_KEY")
    twitter_username: Optional[str] = Field(default=None, alias="TWITTER_USERNAME")
    twitter_password: Optional[str] = Field(default=None, alias="TWITTER_PASSWORD")

    model_config = {"env_file": ".env", "extra": "ignore"}


class ConfigError(Exception):
    """Configuration error."""

    pass


def find_config_file() -> Optional[Path]:
    """Find configuration file in standard locations."""
    candidates = [
        Path("./config.yaml"),
        Path("./config.yml"),
        Path.home() / ".product-ideas" / "config.yaml",
        Path.home() / ".product-ideas" / "config.yml",
    ]

    for path in candidates:
        if path.exists():
            return path
    return None


def load_yaml_config(config_path: Optional[Path] = None) -> AppConfig:
    """Load configuration from YAML file."""
    if config_path is None:
        config_path = find_config_file()

    if config_path is None or not config_path.exists():
        return AppConfig()

    with open(config_path) as f:
        data = yaml.safe_load(f) or {}

    return AppConfig(**data)


def load_config(config_path: Optional[str] = None) -> tuple[AppConfig, EnvSettings]:
    """Load full configuration from file and environment.

    Args:
        config_path: Optional path to config file.

    Returns:
        Tuple of (AppConfig, EnvSettings)

    Raises:
        ConfigError: If required environment variables are missing.
    """
    # Load YAML config
    yaml_path = Path(config_path) if config_path else None
    app_config = load_yaml_config(yaml_path)

    # Load environment settings
    env_settings = EnvSettings()

    return app_config, env_settings


def validate_credentials(env: EnvSettings) -> list[str]:
    """Validate that credentials are set.

    Args:
        env: Environment settings.

    Returns:
        List of validation error messages (empty if all valid).
    """
    errors = []
    if not env.anthropic_api_key:
        errors.append(
            "ANTHROPIC_API_KEY environment variable is not set. "
            "Please set it with: export ANTHROPIC_API_KEY='sk-ant-...'"
        )
    return errors


def get_db_path(config: AppConfig) -> str:
    """Get expanded database path."""
    return os.path.expanduser(config.database.path)


def get_output_dir(config: AppConfig) -> Path:
    """Get output directory path, creating if needed."""
    path = Path(config.output.directory)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_template_path(config: AppConfig) -> Path:
    """Get template file path."""
    return Path(config.output.template_path)


def validate_preset_names(config: AppConfig) -> list[str]:
    """Validate that user-defined preset names don't conflict with built-in presets.

    Args:
        config: The application configuration.

    Returns:
        List of error messages (empty if no conflicts).
    """
    errors = []
    for preset_name in config.analysis.presets.keys():
        if preset_name in BUILTIN_PRESETS:
            errors.append(
                f"User-defined preset '{preset_name}' conflicts with built-in preset. "
                f"Please rename your custom preset in config.yaml."
            )
    return errors


def validate_perplexity_templates(config: AppConfig) -> list[str]:
    """Validate that custom Perplexity query templates contain {focus} placeholder.

    Args:
        config: The application configuration.

    Returns:
        List of error messages (empty if valid).
    """
    return PerplexityConfig.validate_templates(config.scraping.perplexity.query_templates)


def get_preset(name: str, config: Optional[AppConfig] = None) -> FocusPreset:
    """Look up a preset by name from built-in and user-defined presets.

    Args:
        name: The preset name to look up.
        config: Optional AppConfig to check for user-defined presets.

    Returns:
        The FocusPreset matching the name.

    Raises:
        ConfigError: If the preset name is not found.
    """
    # Check built-in presets first
    if name in BUILTIN_PRESETS:
        return BUILTIN_PRESETS[name]

    # Check user-defined presets if config provided
    if config and name in config.analysis.presets:
        return config.analysis.presets[name]

    # Build list of available presets for error message
    available = list(BUILTIN_PRESETS.keys())
    if config:
        available.extend(config.analysis.presets.keys())

    raise ConfigError(
        f"Unknown preset '{name}'. Available presets:\n"
        + "\n".join(f"  - {p}" for p in sorted(available))
    )


def resolve_focus(
    cli_focus: Optional[str] = None,
    cli_preset: Optional[str] = None,
    config: Optional[AppConfig] = None,
) -> str:
    """Resolve the focus description from CLI flags, config, or default.

    Resolution order (highest to lowest priority):
    1. CLI --focus flag (explicit focus description)
    2. CLI --focus-preset flag (preset name)
    3. Config analysis.focus (custom focus description)
    4. Config analysis.focus_preset (preset name)
    5. Default "dev-tools" preset

    Args:
        cli_focus: Focus description from CLI --focus flag.
        cli_preset: Preset name from CLI --focus-preset flag.
        config: Application configuration.

    Returns:
        The resolved focus context string.

    Raises:
        ConfigError: If a specified preset doesn't exist.
    """
    # CLI --focus takes highest priority
    if cli_focus:
        # Handle empty/whitespace focus
        if not cli_focus.strip():
            return get_preset("dev-tools").focus_context
        # Truncate if too long
        if len(cli_focus) > 1000:
            return cli_focus[:1000]
        return cli_focus

    # CLI --focus-preset is next
    if cli_preset:
        return get_preset(cli_preset, config).focus_context

    # Config focus field
    if config and config.analysis.focus:
        focus = config.analysis.focus
        if not focus.strip():
            return get_preset("dev-tools").focus_context
        if len(focus) > 1000:
            return focus[:1000]
        return focus

    # Config focus_preset field
    if config and config.analysis.focus_preset:
        return get_preset(config.analysis.focus_preset, config).focus_context

    # Default to dev-tools preset
    return get_preset("dev-tools").focus_context
