"""Perplexity API client for web search research."""

from datetime import datetime
from typing import Any, Optional, Protocol

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from ..config import EnvSettings
from ..storage.models import WebSearchResult


class PerplexityError(Exception):
    """Perplexity API error."""

    pass


class PerplexityClientProtocol(Protocol):
    """Protocol for Perplexity client implementations."""

    def search(self, query: str, max_results: int = 5) -> WebSearchResult:
        """Perform a web search query.

        Args:
            query: The search query.
            max_results: Maximum results to include.

        Returns:
            WebSearchResult with response and citations.
        """
        ...


class PerplexityClient:
    """Client for Perplexity AI web search API.

    Uses the official perplexityai package with sonar-pro model
    for grounded web search results.
    """

    def __init__(self, env: EnvSettings):
        """Initialize Perplexity client.

        Args:
            env: Environment settings with API key.

        Raises:
            PerplexityError: If API key is not set.
        """
        if not env.perplexity_api_key:
            raise PerplexityError(
                "PERPLEXITY_API_KEY environment variable is not set.\n"
                "Set it with: export PERPLEXITY_API_KEY=\"your_key_here\"\n"
                "Get a key at: https://www.perplexity.ai/api-platform"
            )

        self.api_key = env.perplexity_api_key
        self._client: Optional[Any] = None

    def _get_client(self) -> Any:
        """Lazy-load the Perplexity client."""
        if self._client is None:
            try:
                from perplexity import Perplexity

                self._client = Perplexity(api_key=self.api_key)
            except ImportError:
                raise PerplexityError(
                    "perplexityai package not installed. "
                    "Install with: pip install perplexityai"
                )
        return self._client

    @retry(
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1, max=10, jitter=2),
        reraise=True,
    )
    def search(self, query: str, max_results: int = 5) -> WebSearchResult:
        """Perform a web search query using Perplexity API.

        Args:
            query: The search query.
            max_results: Maximum results to include (used in prompt).

        Returns:
            WebSearchResult with response and citations.

        Raises:
            PerplexityError: If API call fails after retries.
        """
        client = self._get_client()

        try:
            # Use sonar-pro model for grounded web search
            completion = client.chat.completions.create(
                model="sonar-pro",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a market research assistant. Provide factual, "
                            "well-sourced information about market trends, products, "
                            "and user needs. Include specific data points and statistics "
                            "when available. Cite your sources."
                        ),
                    },
                    {
                        "role": "user",
                        "content": query,
                    },
                ],
            )

            # Extract response text
            response_text = ""
            if completion.choices and len(completion.choices) > 0:
                message = completion.choices[0].message
                if hasattr(message, "content") and message.content:
                    response_text = message.content

            # Extract citations if available
            citations: list[str] = []
            if hasattr(completion, "citations") and completion.citations:
                citations = list(completion.citations)

            # Extract key facts from response
            extracted_facts = self._extract_facts(response_text)

            return WebSearchResult(
                query=query,
                response_text=response_text,
                citations=citations,
                extracted_facts=extracted_facts,
                relevance_score=0.8,  # Default high relevance for search results
                fetched_at=datetime.utcnow(),
            )

        except Exception as e:
            raise PerplexityError(f"Perplexity API error: {e}")

    def _extract_facts(self, response_text: str) -> list[str]:
        """Extract key facts from response text.

        Simple extraction based on sentences containing numbers,
        percentages, or key indicator phrases.

        Args:
            response_text: The full response text.

        Returns:
            List of extracted fact strings.
        """
        facts: list[str] = []
        if not response_text:
            return facts

        # Split into sentences
        sentences = response_text.replace("\n", " ").split(".")

        # Indicators of factual statements
        fact_indicators = [
            "%",
            "million",
            "billion",
            "market size",
            "growth",
            "revenue",
            "users",
            "according to",
            "study",
            "research",
            "survey",
            "report",
            "$",
        ]

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence or len(sentence) < 20:
                continue

            # Check for fact indicators
            sentence_lower = sentence.lower()
            for indicator in fact_indicators:
                if indicator in sentence_lower:
                    facts.append(sentence + ".")
                    break

            # Limit to 10 facts
            if len(facts) >= 10:
                break

        return facts


class MockPerplexityClient:
    """Mock Perplexity client for testing.

    Returns deterministic responses without making API calls.
    """

    def __init__(self, responses: Optional[dict[str, WebSearchResult]] = None):
        """Initialize mock client.

        Args:
            responses: Optional mapping of queries to responses.
        """
        self.responses = responses or {}
        self.calls: list[str] = []

    def search(self, query: str, max_results: int = 5) -> WebSearchResult:
        """Return mock search results.

        Args:
            query: The search query.
            max_results: Ignored in mock.

        Returns:
            Mock WebSearchResult.
        """
        self.calls.append(query)

        # Return configured response if available
        if query in self.responses:
            return self.responses[query]

        # Return default mock response
        return WebSearchResult(
            query=query,
            response_text=(
                f"Mock search results for: {query}\n\n"
                "The market for this type of product is growing rapidly. "
                "According to recent studies, the market size is estimated at $50 billion "
                "with a 15% annual growth rate. Users report high satisfaction rates "
                "with existing solutions but note several pain points including "
                "complexity and pricing concerns."
            ),
            citations=[
                "https://example.com/market-report",
                "https://example.com/industry-analysis",
            ],
            extracted_facts=[
                "The market size is estimated at $50 billion.",
                "Annual growth rate of 15%.",
                "Users report high satisfaction rates.",
            ],
            relevance_score=0.9,
            fetched_at=datetime.utcnow(),
        )
