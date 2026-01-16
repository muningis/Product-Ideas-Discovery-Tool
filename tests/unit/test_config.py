"""Unit tests for configuration handling."""

import os
import pytest
import tempfile
from pathlib import Path

import yaml

from src.config import (
    AppConfig,
    AnalysisConfig,
    OutputConfig,
    ScrapingConfig,
    RedditConfig,
    TwitterConfig,
    ProductHuntConfig,
    HackerNewsConfig,
    DatabaseConfig,
    EnvSettings,
    ConfigError,
    load_config,
    validate_credentials,
    get_db_path,
)


class TestScrapingConfig:
    """Test scraping configuration."""

    def test_default_values(self):
        config = ScrapingConfig()
        assert config.days_back == 90
        assert config.rate_limit_seconds == 2.0
        assert config.max_items_per_source == 500

    def test_reddit_config(self):
        reddit = RedditConfig(subreddits=["python", "programming"])
        assert len(reddit.subreddits) == 2

    def test_twitter_config(self):
        twitter = TwitterConfig()
        assert len(twitter.nitter_instances) > 0

    def test_producthunt_config(self):
        ph = ProductHuntConfig()
        assert len(ph.categories) > 0

    def test_hackernews_config(self):
        hn = HackerNewsConfig(min_points=10)
        assert hn.min_points == 10


class TestAnalysisConfig:
    """Test analysis configuration."""

    def test_default_values(self):
        config = AnalysisConfig()
        assert config.model == "claude-sonnet-4-20250514"
        assert config.batch_size == 30
        assert config.validation_passes == 1

    def test_custom_values(self):
        config = AnalysisConfig(
            model="claude-3-opus-20240229",
            batch_size=50,
        )
        assert config.model == "claude-3-opus-20240229"
        assert config.batch_size == 50


class TestOutputConfig:
    """Test output configuration."""

    def test_default_values(self):
        config = OutputConfig()
        assert config.directory == "./output"
        assert config.template_path == "./templates/proposal.md"

    def test_custom_paths(self):
        config = OutputConfig(
            directory="/custom/reports",
            template_path="/custom/template.md",
        )
        assert config.directory == "/custom/reports"


class TestDatabaseConfig:
    """Test database configuration."""

    def test_default_path(self):
        config = DatabaseConfig()
        assert "product-ideas" in config.path

    def test_custom_path(self):
        config = DatabaseConfig(path="/custom/db.sqlite")
        assert config.path == "/custom/db.sqlite"


class TestAppConfig:
    """Test full application configuration."""

    def test_default_config(self):
        config = AppConfig()
        assert config.scraping is not None
        assert config.analysis is not None
        assert config.output is not None
        assert config.database is not None

    def test_nested_config(self):
        config = AppConfig(
            scraping=ScrapingConfig(days_back=60),
            analysis=AnalysisConfig(batch_size=20),
        )
        assert config.scraping.days_back == 60
        assert config.analysis.batch_size == 20


class TestEnvSettings:
    """Test environment settings."""

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-123")

        env = EnvSettings()
        assert env.anthropic_api_key == "test-key-123"

    def test_optional_twitter_creds(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        monkeypatch.delenv("TWITTER_USERNAME", raising=False)
        monkeypatch.delenv("TWITTER_PASSWORD", raising=False)

        env = EnvSettings()
        assert env.twitter_username is None
        assert env.twitter_password is None


class TestLoadConfig:
    """Test configuration loading."""

    def test_load_default_config(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        # Remove any existing config file influence
        monkeypatch.chdir(tempfile.gettempdir())

        config, env = load_config(None)
        assert config is not None
        assert env.anthropic_api_key == "test-key"

    def test_load_from_yaml(self, monkeypatch, tmp_path):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "yaml-test-key")

        config_file = tmp_path / "config.yaml"
        config_file.write_text(
            yaml.dump(
                {
                    "scraping": {
                        "days_back": 45,
                        "rate_limit_seconds": 3.0,
                    },
                    "analysis": {
                        "batch_size": 25,
                    },
                }
            )
        )

        config, env = load_config(str(config_file))
        assert config.scraping.days_back == 45
        assert config.scraping.rate_limit_seconds == 3.0
        assert config.analysis.batch_size == 25


class TestValidateCredentials:
    """Test credential validation."""

    def test_valid_credentials(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "valid-key")

        env = EnvSettings()
        errors = validate_credentials(env)
        assert len(errors) == 0

    def test_missing_api_key(self, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

        # Create env with missing key
        env = EnvSettings(_env_file=None)

        errors = validate_credentials(env)
        assert len(errors) == 1
        assert "ANTHROPIC_API_KEY" in errors[0]


class TestGetDbPath:
    """Test database path resolution."""

    def test_default_path(self):
        config = AppConfig()
        path = get_db_path(config)

        assert "product-ideas" in path
        assert path.endswith("data.db")

    def test_custom_path(self):
        config = AppConfig(database=DatabaseConfig(path="/custom/path/mydb.db"))
        path = get_db_path(config)

        assert path == "/custom/path/mydb.db"

    def test_expands_tilde(self):
        config = AppConfig(database=DatabaseConfig(path="~/mydb.db"))
        path = get_db_path(config)

        assert "~" not in path
        assert path.endswith("mydb.db")
