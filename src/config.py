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


class ScrapingConfig(BaseModel):
    """Scraping configuration."""

    days_back: int = 90
    rate_limit_seconds: float = 2.0
    max_items_per_source: int = 500
    reddit: RedditConfig = Field(default_factory=RedditConfig)
    twitter: TwitterConfig = Field(default_factory=TwitterConfig)
    producthunt: ProductHuntConfig = Field(default_factory=ProductHuntConfig)
    hackernews: HackerNewsConfig = Field(default_factory=HackerNewsConfig)


class AnalysisConfig(BaseModel):
    """Analysis pipeline configuration."""

    model: str = "claude-sonnet-4-20250514"
    batch_size: int = 30
    validation_passes: int = 1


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
