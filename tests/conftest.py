"""Shared pytest fixtures."""

import os
import tempfile
from pathlib import Path
from datetime import datetime

import pytest

from src.ai.client import MockAIClient
from src.scrapers.perplexity import MockPerplexityClient
from src.storage.models import WebSearchResult


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Ensure clean environment for each test."""
    # Set a default API key for tests that need it
    if "ANTHROPIC_API_KEY" not in os.environ:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-api-key-for-testing")

    # Set a default Perplexity API key for tests
    if "PERPLEXITY_API_KEY" not in os.environ:
        monkeypatch.setenv("PERPLEXITY_API_KEY", "test-perplexity-key-for-testing")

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


@pytest.fixture
def mock_ai_client():
    """Create a mock AI client for testing.

    Returns a MockAIClient with default responses for all stages.
    Use this fixture to avoid making real API calls in tests.
    """
    return MockAIClient()


@pytest.fixture
def mock_ai_client_with_responses():
    """Factory fixture for creating MockAIClient with custom responses.

    Example usage:
        def test_something(mock_ai_client_with_responses):
            client = mock_ai_client_with_responses({
                "summarize": {"themes": [{"name": "Custom"}]}
            })
    """

    def _create_client(responses: dict = None, text_responses: dict = None):
        return MockAIClient(responses=responses, text_responses=text_responses)

    return _create_client


@pytest.fixture
def mock_perplexity_client():
    """Create a mock Perplexity client for testing.

    Returns a MockPerplexityClient with default responses.
    Use this fixture to avoid making real Perplexity API calls in tests.
    """
    return MockPerplexityClient()


@pytest.fixture
def mock_perplexity_client_with_responses():
    """Factory fixture for creating MockPerplexityClient with custom responses.

    Example usage:
        def test_something(mock_perplexity_client_with_responses):
            client = mock_perplexity_client_with_responses({
                "market size query": WebSearchResult(...)
            })
    """

    def _create_client(responses: dict[str, WebSearchResult] = None):
        return MockPerplexityClient(responses=responses)

    return _create_client


@pytest.fixture
def sample_web_search_result():
    """Create a sample WebSearchResult for testing."""
    return WebSearchResult(
        query="market size for developer tools",
        response_text=(
            "The developer tools market is estimated at $30 billion in 2024, "
            "with a projected growth rate of 12% annually. Key players include "
            "GitHub, GitLab, and JetBrains. According to recent surveys, 70% of "
            "developers report spending more than 2 hours daily on tooling."
        ),
        citations=[
            "https://example.com/dev-tools-report-2024",
            "https://example.com/market-analysis",
        ],
        extracted_facts=[
            "The developer tools market is estimated at $30 billion in 2024.",
            "Projected growth rate of 12% annually.",
            "70% of developers report spending more than 2 hours daily on tooling.",
        ],
        relevance_score=0.85,
        fetched_at=datetime.utcnow(),
    )


@pytest.fixture
def sample_proposal_data():
    """Create sample proposal data for testing refinement."""
    return {
        "proposal_id": "prop_test001",
        "gap_id": "gap_test001",
        "product_name": "DevFlow",
        "tagline": "Streamline your development workflow",
        "problem_statement": "Developers waste time context-switching between tools",
        "solution_approach": "Unified dashboard integrating common dev tools",
        "target_audience": {
            "primary": "Full-stack developers",
            "secondary": "Dev team leads",
        },
        "hackathon_scope": "MVP with GitHub and Jira integration",
        "success_criteria": [
            "50 beta users in first month",
            "80% report time savings",
        ],
        "key_features": [
            "Unified notifications",
            "Cross-tool search",
            "Custom workflows",
        ],
        "evidence_refs": ["reddit_post_123", "hn_comment_456"],
        "risks": ["Integration complexity", "User adoption"],
        "next_steps": ["Build GitHub integration", "User interviews"],
        "confidence_score": 0.75,
    }


@pytest.fixture
def sample_product_proposal():
    """Create a sample ProductProposal model for testing."""
    from src.storage.models import ProductProposal

    return ProductProposal(
        proposal_id="prop_test001",
        gap_id="gap_test001",
        problem_statement="Developers waste time context-switching between tools",
        solution_approach="Unified dashboard integrating common dev tools",
        target_audience={
            "primary": "Full-stack developers",
            "secondary": "Dev team leads",
        },
        hackathon_scope="MVP with GitHub and Jira integration",
        success_criteria=[
            "50 beta users in first month",
            "80% report time savings",
        ],
        evidence_refs=["reddit_post_123", "hn_comment_456"],
    )


@pytest.fixture
def sample_pipeline_state():
    """Create a sample PipelineState for testing."""
    from src.storage.models import (
        Conclusion,
        ConfidenceLevel,
        PipelineStage,
        PipelineState,
    )

    return PipelineState(
        state_id="state_test123456",
        original_proposal_id="prop_test001",
        user_idea="A mobile app for developer productivity",
        current_stage=PipelineStage.RESEARCH,
        completed_stages=[],
        is_quick_mode=False,
        skipped_stages=[],
    )


@pytest.fixture
def sample_conclusion():
    """Create a sample Conclusion for testing."""
    from src.storage.models import Conclusion, ConfidenceLevel

    return Conclusion(
        conclusion_id="conc_001",
        statement="Developer tools market is growing 12% annually",
        supporting_evidence=[
            "Market research shows 12% CAGR",
            "Enterprise spending on dev tools increased 15% in 2024",
        ],
        confidence=ConfidenceLevel.LOW,
        verification_status="pending",
    )


@pytest.fixture
def sample_verification_result():
    """Create a sample VerificationResult for testing."""
    from src.storage.models import VerificationResult

    return VerificationResult(
        conclusion_id="conc_001",
        query="developer tools market growth rate",
        confirming_facts=[
            "Gartner reports 12% CAGR for developer tools",
            "IDC forecasts $30B market by 2026",
        ],
        contradicting_facts=[],
        search_succeeded=True,
    )
