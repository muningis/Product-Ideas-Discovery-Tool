"""Unit tests for mock AI clients.

These tests verify that:
1. MockAIClient returns deterministic responses
2. No real API calls are made during testing
"""

import pytest
from unittest.mock import patch, MagicMock

from src.ai.client import MockAIClient, AIClient
from src.scrapers.perplexity import MockPerplexityClient, PerplexityClient
from src.storage.models import AnalysisStage


class TestMockAIClientDeterministic:
    """Tests verifying MockAIClient returns deterministic responses."""

    def test_returns_same_response_for_same_stage(self) -> None:
        """Same stage should always return the same response."""
        client = MockAIClient()

        # Call multiple times with same stage
        response1, _, _ = client.call_with_json_response(
            prompt="Test prompt",
            stage=AnalysisStage.SUMMARIZE,
        )
        response2, _, _ = client.call_with_json_response(
            prompt="Test prompt",
            stage=AnalysisStage.SUMMARIZE,
        )

        assert response1 == response2

    def test_different_stages_return_appropriate_responses(self) -> None:
        """Different stages should return stage-appropriate responses."""
        client = MockAIClient()

        summarize_result, _, _ = client.call_with_json_response(
            prompt="Test", stage=AnalysisStage.SUMMARIZE
        )
        gaps_result, _, _ = client.call_with_json_response(
            prompt="Test", stage=AnalysisStage.GAPS
        )
        proposal_result, _, _ = client.call_with_json_response(
            prompt="Test", stage=AnalysisStage.PROPOSAL
        )

        # Each stage has appropriate structure
        assert "themes" in summarize_result
        assert "gaps" in gaps_result
        assert "proposals" in proposal_result

    def test_custom_responses_override_defaults(self) -> None:
        """Custom responses should override default responses."""
        custom_response = {
            "custom_key": "custom_value",
            "items": [1, 2, 3],
        }
        client = MockAIClient(
            responses={"summarize": custom_response}
        )

        result, _, _ = client.call_with_json_response(
            prompt="Test", stage=AnalysisStage.SUMMARIZE
        )

        assert result == custom_response
        assert result["custom_key"] == "custom_value"

    def test_tracks_all_calls(self) -> None:
        """MockAIClient should track all calls made to it."""
        client = MockAIClient()

        client.call_claude("Prompt 1", stage=AnalysisStage.SUMMARIZE)
        client.call_with_json_response("Prompt 2", stage=AnalysisStage.GAPS)

        assert len(client.calls) == 2
        assert client.calls[0]["method"] == "call_claude"
        assert client.calls[1]["method"] == "call_with_json_response"

    def test_always_returns_cached_flag_true(self) -> None:
        """Mock responses should indicate they are cached."""
        client = MockAIClient()

        _, _, was_cached = client.call_claude("Test", stage=AnalysisStage.SUMMARIZE)

        assert was_cached is True

    def test_tokens_always_zero(self) -> None:
        """Mock client should not count tokens."""
        client = MockAIClient()

        _, tokens, _ = client.call_claude("Test", stage=AnalysisStage.SUMMARIZE)

        assert tokens == 0
        assert client.get_total_tokens() == 0


class TestMockPerplexityClientDeterministic:
    """Tests verifying MockPerplexityClient returns deterministic responses."""

    def test_returns_same_response_for_same_query(self) -> None:
        """Same query should always return the same response."""
        client = MockPerplexityClient()

        result1 = client.search("market size for developer tools")
        result2 = client.search("market size for developer tools")

        assert result1.response_text == result2.response_text

    def test_custom_responses_work(self) -> None:
        """Custom responses should be returned for matching queries."""
        from src.storage.models import WebSearchResult

        custom_result = WebSearchResult(
            query="test query",
            response_text="Custom response for test query",
            citations=["https://example.com"],
            extracted_facts=["Custom fact"],
            relevance_score=0.95,
        )
        custom_responses = {
            "test query": custom_result,
        }
        client = MockPerplexityClient(responses=custom_responses)

        result = client.search("test query")

        assert "Custom response for test query" in result.response_text

    def test_tracks_all_searches(self) -> None:
        """MockPerplexityClient should track all searches."""
        client = MockPerplexityClient()

        client.search("query 1")
        client.search("query 2")
        client.search("query 3")

        # MockPerplexityClient uses 'calls' attribute to track queries
        assert len(client.calls) == 3
        assert "query 1" in client.calls
        assert "query 2" in client.calls


class TestNoRealAPICallsDuringTests:
    """Tests verifying no real API calls are made."""

    def test_mock_ai_client_does_not_call_anthropic(self) -> None:
        """MockAIClient should not make any Anthropic API calls."""
        with patch("anthropic.Anthropic") as mock_anthropic:
            client = MockAIClient()

            # Make several calls
            client.call_claude("Test 1")
            client.call_claude("Test 2")
            client.call_with_json_response("Test 3")

            # Anthropic should never be instantiated
            mock_anthropic.assert_not_called()

    def test_mock_perplexity_client_does_not_call_api(self) -> None:
        """MockPerplexityClient should not make any Perplexity API calls."""
        # Patch the perplexity module import
        with patch.dict("sys.modules", {"perplexity": MagicMock()}):
            with patch("src.scrapers.perplexity.Perplexity", create=True) as mock_perplexity:
                client = MockPerplexityClient()

                # Make several searches
                client.search("Query 1")
                client.search("Query 2")

                # Perplexity client should never be instantiated
                mock_perplexity.assert_not_called()

    def test_fixtures_use_mock_clients(self, mock_ai_client, mock_perplexity_client) -> None:
        """Fixtures should provide mock clients, not real ones."""
        # Verify mock AI client
        assert isinstance(mock_ai_client, MockAIClient)

        # Verify mock Perplexity client
        assert isinstance(mock_perplexity_client, MockPerplexityClient)

    def test_real_ai_client_requires_api_key(self) -> None:
        """Real AIClient should require an API key and fail without one."""
        from src.ai.client import AIError

        mock_env = MagicMock()
        mock_env.anthropic_api_key = None  # No API key

        mock_config = MagicMock()
        mock_db = MagicMock()

        with pytest.raises(AIError, match="ANTHROPIC_API_KEY"):
            AIClient(mock_env, mock_config, mock_db)

    def test_real_perplexity_client_requires_api_key(self) -> None:
        """Real PerplexityClient should require an API key."""
        from src.scrapers.perplexity import PerplexityError

        mock_env = MagicMock()
        mock_env.perplexity_api_key = None  # No API key

        with pytest.raises(PerplexityError, match="PERPLEXITY_API_KEY"):
            PerplexityClient(env=mock_env)


class TestMockClientProtocolCompliance:
    """Tests verifying mock clients implement the same interface as real clients."""

    def test_mock_ai_client_has_call_claude_method(self) -> None:
        """MockAIClient should have call_claude method."""
        client = MockAIClient()
        assert hasattr(client, "call_claude")
        assert callable(client.call_claude)

    def test_mock_ai_client_has_call_with_json_response_method(self) -> None:
        """MockAIClient should have call_with_json_response method."""
        client = MockAIClient()
        assert hasattr(client, "call_with_json_response")
        assert callable(client.call_with_json_response)

    def test_mock_ai_client_has_token_methods(self) -> None:
        """MockAIClient should have token tracking methods."""
        client = MockAIClient()
        assert hasattr(client, "get_total_tokens")
        assert hasattr(client, "reset_token_count")

    def test_mock_perplexity_client_has_search_method(self) -> None:
        """MockPerplexityClient should have search method."""
        client = MockPerplexityClient()
        assert hasattr(client, "search")
        assert callable(client.search)

    def test_mock_perplexity_client_search_returns_web_search_result(self) -> None:
        """MockPerplexityClient.search should return WebSearchResult."""
        from src.storage.models import WebSearchResult

        client = MockPerplexityClient()
        result = client.search("test query")

        assert isinstance(result, WebSearchResult)
        assert result.query == "test query"
