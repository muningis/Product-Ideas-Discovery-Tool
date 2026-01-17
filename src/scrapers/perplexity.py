"""Perplexity API client and scraper for web search research."""

import hashlib
import logging
import os
from datetime import datetime
from typing import Any, Optional, Protocol

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from ..config import EnvSettings, ScrapingConfig
from ..storage.database import Database
from ..storage.models import (
    ContentType,
    NormalizedContent,
    PerplexityQuery,
    QueryCategory,
    RawPost,
    Source,
    WebSearchResult,
)

logger = logging.getLogger(__name__)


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


# Default query templates covering 5 research angles (FR-006)
DEFAULT_QUERY_TEMPLATES: list[tuple[str, QueryCategory]] = [
    ("{focus} market size and trends", QueryCategory.MARKET_TRENDS),
    ("common pain points and complaints about {focus}", QueryCategory.PAIN_POINTS),
    ("top competitors in {focus} space", QueryCategory.COMPETITORS),
    ("emerging solutions and startups in {focus}", QueryCategory.SOLUTIONS),
    ("{focus} industry statistics and growth", QueryCategory.STATISTICS),
]

# Content type mapping from query category
CATEGORY_TO_CONTENT_TYPE: dict[QueryCategory, ContentType] = {
    QueryCategory.MARKET_TRENDS: ContentType.DISCUSSION,
    QueryCategory.PAIN_POINTS: ContentType.COMPLAINT,
    QueryCategory.COMPETITORS: ContentType.PRODUCT_LAUNCH,
    QueryCategory.SOLUTIONS: ContentType.PRODUCT_LAUNCH,
    QueryCategory.STATISTICS: ContentType.DISCUSSION,
}


def calculate_perplexity_engagement(result: WebSearchResult) -> int:
    """Calculate engagement score for Perplexity results.

    Score based on:
    - Number of citations (each = +10, max 50)
    - Number of extracted facts (each = +5, max 30)
    - Relevance score (0-1 scaled to 0-20)

    Args:
        result: The WebSearchResult to score.

    Returns:
        Engagement score 0-100.
    """
    citation_score = min(50, len(result.citations) * 10)
    fact_score = min(30, len(result.extracted_facts) * 5)
    relevance_score = int(result.relevance_score * 20)
    return min(100, citation_score + fact_score + relevance_score)


class PerplexityScraper:
    """Scraper adapter that wraps PerplexityClient for discovery workflow.

    Implements scraper interface but generates queries based on focus context
    rather than paginating existing content.
    """

    def __init__(
        self,
        config: ScrapingConfig,
        db: Database,
        focus_context: Optional[str] = None,
    ):
        """Initialize Perplexity scraper.

        Args:
            config: Scraping configuration.
            db: Database instance.
            focus_context: Focus description for query generation.
        """
        self.config = config
        self.db = db
        self._focus_context = focus_context or "developer tools"
        self._client: Optional[PerplexityClient] = None
        self._env: Optional[EnvSettings] = None

    @property
    def source(self) -> Source:
        """Return the source enum for this scraper."""
        return Source.PERPLEXITY

    @property
    def source_name(self) -> str:
        """Return the source name string."""
        return self.source.value

    def _get_client(self) -> PerplexityClient:
        """Get or create Perplexity client."""
        if self._client is None:
            if self._env is None:
                self._env = EnvSettings()
            self._client = PerplexityClient(self._env)
        return self._client

    def _generate_queries(
        self,
        focus_context: str,
        days_back: Optional[int] = None,
    ) -> list[PerplexityQuery]:
        """Generate queries based on focus context and templates.

        Args:
            focus_context: The focus description for query generation.
            days_back: Optional days parameter to include in queries.

        Returns:
            List of PerplexityQuery objects.
        """
        perplexity_config = self.config.perplexity
        queries_per_run = perplexity_config.queries_per_run

        # Use custom templates if provided, otherwise use defaults
        if perplexity_config.query_templates:
            templates = [
                (t, QueryCategory.MARKET_TRENDS)  # Default category for custom templates
                for t in perplexity_config.query_templates[:queries_per_run]
            ]
        else:
            templates = DEFAULT_QUERY_TEMPLATES[:queries_per_run]

        queries: list[PerplexityQuery] = []
        for template, category in templates:
            query_text = template.format(focus=focus_context)

            # Add date range context if specified (FR-008)
            if days_back:
                query_text += f" in the last {days_back} days"

            queries.append(
                PerplexityQuery(
                    query_text=query_text,
                    focus_context=focus_context,
                    category=category,
                    date_range_days=days_back,
                    template_used=template,
                )
            )

        return queries

    def _do_request(self, query: PerplexityQuery) -> WebSearchResult:
        """Execute a single Perplexity search query.

        Args:
            query: The query to execute.

        Returns:
            WebSearchResult from Perplexity API.
        """
        client = self._get_client()
        logger.info(f"Executing Perplexity query: {query.query_text}")
        result = client.search(query.query_text)
        logger.info(
            f"Query completed with {len(result.citations)} citations, "
            f"{len(result.extracted_facts)} facts"
        )
        return result

    def scrape(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> list[RawPost]:
        """Scrape content via Perplexity queries.

        Args:
            days_back: Number of days for date context in queries.
            max_items: Ignored (query count controlled by config).

        Returns:
            List of RawPost objects with Perplexity results.
        """
        # Check if Perplexity is enabled
        if not self.config.perplexity.enabled:
            logger.info("Perplexity scraping is disabled in config")
            return []

        # Validate API key
        api_key = os.environ.get("PERPLEXITY_API_KEY")
        if not api_key:
            raise PerplexityError(
                "PERPLEXITY_API_KEY environment variable is not set.\n"
                "Set it with: export PERPLEXITY_API_KEY=\"your_key_here\"\n"
                "Get a key at: https://www.perplexity.ai/api-platform"
            )

        focus = self._focus_context
        days = days_back or self.config.days_back
        queries = self._generate_queries(focus, days)

        posts: list[RawPost] = []
        for query in queries:
            try:
                result = self._do_request(query)

                # Record API usage
                self.db.record_api_usage(
                    api_name="perplexity",
                    call_type="search",
                    tokens_used=0,  # Perplexity doesn't expose token usage
                )

                # Generate unique external_id
                timestamp = result.fetched_at.isoformat()
                external_id = hashlib.sha256(
                    f"{query.query_text}:{timestamp}".encode()
                ).hexdigest()[:16]

                # Store result as RawPost
                post = RawPost(
                    source=Source.PERPLEXITY,
                    external_id=external_id,
                    data={
                        "query": query.model_dump(),
                        "result": result.model_dump(),
                    },
                    scraped_at=result.fetched_at,
                )
                posts.append(post)
                logger.info(f"Successfully scraped query: {query.query_text[:50]}...")

            except PerplexityError as e:
                logger.error(f"Query failed: {query.query_text} - {e}")
                # Continue with other queries

        return posts

    def normalize(self, raw_post: RawPost) -> NormalizedContent:
        """Normalize raw Perplexity result to standard format.

        Args:
            raw_post: Raw scraped data containing query and result.

        Returns:
            Normalized content for analysis pipeline.
        """
        data = raw_post.data
        query_data = data.get("query", {})
        result_data = data.get("result", {})

        # Parse WebSearchResult from stored data
        result = WebSearchResult(**result_data)

        # Determine content type from query category
        category_str = query_data.get("category", "market_trends")
        try:
            category = QueryCategory(category_str)
        except ValueError:
            category = QueryCategory.MARKET_TRENDS

        content_type = CATEGORY_TO_CONTENT_TYPE.get(
            category, ContentType.DISCUSSION
        )

        # Calculate engagement score
        engagement = calculate_perplexity_engagement(result)

        return NormalizedContent(
            raw_post_id=raw_post.id or 0,
            content_type=content_type,
            title=result.query,
            body=result.response_text,
            engagement_score=engagement,
            source=Source.PERPLEXITY,
            external_url=result.citations[0] if result.citations else None,
            created_at=result.fetched_at,
        )

    def scrape_and_store(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> tuple[int, int]:
        """Scrape content and store in database.

        Args:
            days_back: Number of days for date context in queries.
            max_items: Ignored (query count controlled by config).

        Returns:
            Tuple of (total_scraped, new_items) counts.
        """
        posts = self.scrape(days_back, max_items)
        total = len(posts)
        new_count = 0

        for post in posts:
            if not self.db.raw_post_exists(self.source, post.external_id):
                post_id = self.db.upsert_raw_post(post)
                post.id = post_id

                # Normalize and store
                normalized = self.normalize(post)
                normalized.raw_post_id = post_id
                self.db.insert_normalized_content(normalized)
                new_count += 1

        return total, new_count
