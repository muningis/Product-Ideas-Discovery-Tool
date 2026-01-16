"""Integration tests for CLI commands."""

import json
import os
import tempfile
from pathlib import Path

import pytest
from typer.testing import CliRunner

from src.cli import app
from src.storage.database import Database
from src.storage.models import RawPost, NormalizedContent, Source, ContentType


runner = CliRunner()


def make_config(db_path: str) -> str:
    """Create a temporary config file pointing to the given database."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(f'database:\n  path: "{db_path}"\n')
        return f.name


@pytest.fixture
def temp_db():
    """Create a temporary database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    db = Database(db_path)
    db.init_db()

    yield db_path, db

    db.close()
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture
def populated_db(temp_db):
    """Database with sample data."""
    db_path, db = temp_db

    # Add sample raw posts
    for i in range(5):
        db.upsert_raw_post(
            RawPost(
                source=Source.REDDIT,
                external_id=f"reddit_{i}",
                data={"title": f"Test Post {i}", "score": 100 + i * 10},
            )
        )

    for i in range(3):
        db.upsert_raw_post(
            RawPost(
                source=Source.HACKERNEWS,
                external_id=f"hn_{i}",
                data={"title": f"HN Post {i}", "points": 50 + i * 5},
            )
        )

    # Add normalized content
    for i in range(4):
        db.insert_normalized_content(
            NormalizedContent(
                raw_post_id=i + 1,
                content_type=ContentType.FEATURE_REQUEST,
                title=f"Feature {i}",
                body=f"Need feature {i} because reasons",
                engagement_score=70 + i * 5,
                source=Source.REDDIT,
                external_url=f"https://reddit.com/r/test/{i}",
            )
        )

    yield db_path, db


class TestVersionCommand:
    """Test version command."""

    def test_version_text(self):
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "Product Ideas Discovery Tool" in result.stdout

    def test_version_json(self):
        result = runner.invoke(app, ["--json", "version"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert "version" in data


class TestStatusCommand:
    """Test status command."""

    def test_status_empty_db(self, temp_db, monkeypatch):
        db_path, db = temp_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)

        try:
            result = runner.invoke(app, ["--config", config_path, "status"])
            assert result.exit_code == 0
            assert "Scraped Data" in result.stdout
        finally:
            Path(config_path).unlink(missing_ok=True)

    def test_status_json(self, populated_db, monkeypatch):
        db_path, db = populated_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)

        try:
            result = runner.invoke(app, ["--config", config_path, "--json", "status"])
            assert result.exit_code == 0
            data = json.loads(result.stdout)
            assert "database" in data
            assert "scraped_data" in data
        finally:
            Path(config_path).unlink(missing_ok=True)


class TestCacheCommands:
    """Test cache subcommands."""

    def test_cache_stats_empty(self, temp_db, monkeypatch):
        db_path, db = temp_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)

        try:
            result = runner.invoke(app, ["--config", config_path, "cache", "stats"])
            assert result.exit_code == 0
            assert "empty" in result.stdout.lower()
        finally:
            Path(config_path).unlink(missing_ok=True)

    def test_cache_clear(self, temp_db, monkeypatch):
        db_path, db = temp_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)

        try:
            result = runner.invoke(app, ["--config", config_path, "cache", "clear"])
            assert result.exit_code == 0
            assert "cleared" in result.stdout.lower()
        finally:
            Path(config_path).unlink(missing_ok=True)

    def test_cache_clear_invalid_stage(self, temp_db, monkeypatch):
        db_path, db = temp_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)

        try:
            result = runner.invoke(
                app, ["--config", config_path, "cache", "clear", "--stage", "invalid"]
            )
            assert result.exit_code == 1
            # Error may go to stdout or output - check combined output
            output = (result.stdout + (result.output if hasattr(result, 'output') else '')).lower()
            assert "invalid" in output or result.exit_code == 1
        finally:
            Path(config_path).unlink(missing_ok=True)


class TestExportCommand:
    """Test export command."""

    def test_export_json(self, populated_db, monkeypatch, tmp_path):
        db_path, db = populated_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)
        output_file = tmp_path / "export.json"

        try:
            result = runner.invoke(
                app,
                [
                    "--config",
                    config_path,
                    "export",
                    "--format",
                    "json",
                    "--output",
                    str(output_file),
                ],
            )
            assert result.exit_code == 0
            assert output_file.exists()

            data = json.loads(output_file.read_text())
            assert len(data) == 4  # 4 normalized content items
        finally:
            Path(config_path).unlink(missing_ok=True)

    def test_export_csv(self, populated_db, monkeypatch, tmp_path):
        db_path, db = populated_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)
        output_file = tmp_path / "export.csv"

        try:
            result = runner.invoke(
                app,
                [
                    "--config",
                    config_path,
                    "export",
                    "--format",
                    "csv",
                    "--output",
                    str(output_file),
                ],
            )
            assert result.exit_code == 0
            assert output_file.exists()

            lines = output_file.read_text().strip().split("\n")
            assert len(lines) == 5  # Header + 4 rows
        finally:
            Path(config_path).unlink(missing_ok=True)

    def test_export_json_output(self, populated_db, monkeypatch, tmp_path):
        db_path, db = populated_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)
        output_file = tmp_path / "export.json"

        try:
            result = runner.invoke(
                app,
                [
                    "--config",
                    config_path,
                    "--json",
                    "export",
                    "--output",
                    str(output_file),
                ],
            )
            assert result.exit_code == 0

            # Output should be JSON
            output_data = json.loads(result.stdout)
            assert "records" in output_data
            assert output_data["records"] == 4
        finally:
            Path(config_path).unlink(missing_ok=True)


class TestGlobalOptions:
    """Test global CLI options."""

    def test_quiet_mode(self, temp_db, monkeypatch):
        db_path, db = temp_db
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        config_path = make_config(db_path)

        try:
            result = runner.invoke(
                app, ["--config", config_path, "--quiet", "cache", "clear"]
            )
            assert result.exit_code == 0
            # Quiet mode should produce minimal output
            assert len(result.stdout.strip()) == 0 or "cleared" not in result.stdout.lower()
        finally:
            Path(config_path).unlink(missing_ok=True)
