"""Shared pytest fixtures."""

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Ensure clean environment for each test."""
    # Set a default API key for tests that need it
    if "ANTHROPIC_API_KEY" not in os.environ:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-api-key-for-testing")

    # Clear Twitter credentials by default
    monkeypatch.delenv("TWITTER_USERNAME", raising=False)
    monkeypatch.delenv("TWITTER_PASSWORD", raising=False)


@pytest.fixture
def temp_dir():
    """Create a temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_api_response():
    """Factory for mock API responses."""

    def _make_response(content: dict, tokens: int = 100):
        class MockMessage:
            def __init__(self):
                self.content = [type("Block", (), {"text": str(content)})()]
                self.usage = type(
                    "Usage", (), {"input_tokens": tokens // 2, "output_tokens": tokens // 2}
                )()

        return MockMessage()

    return _make_response
