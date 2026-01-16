"""Abstract base scraper class with rate limiting and retry logic."""

import random
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Optional

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from ..config import ScrapingConfig
from ..storage.database import Database
from ..storage.models import ContentType, NormalizedContent, RawPost, Source


class ScraperError(Exception):
    """Base exception for scraper errors."""

    pass


class RateLimitError(ScraperError):
    """Raised when rate limit is hit."""

    pass


class BaseScraper(ABC):
    """Abstract base class for all scrapers.

    Provides:
    - Rate limiting with configurable delays
    - Retry with exponential backoff + jitter (FR-021)
    - Deduplication check against database (FR-007)
    """

    def __init__(
        self,
        config: ScrapingConfig,
        db: Database,
    ):
        """Initialize scraper.

        Args:
            config: Scraping configuration.
            db: Database instance for deduplication checks.
        """
        self.config = config
        self.db = db
        self._last_request_time: Optional[float] = None

    @property
    @abstractmethod
    def source(self) -> Source:
        """Return the source enum for this scraper."""
        pass

    @property
    def source_name(self) -> str:
        """Return the source name string."""
        return self.source.value

    @property
    def rate_limit_seconds(self) -> float:
        """Get rate limit delay in seconds."""
        return self.config.rate_limit_seconds

    def _wait_for_rate_limit(self) -> None:
        """Wait to respect rate limiting."""
        if self._last_request_time is not None:
            elapsed = time.time() - self._last_request_time
            wait_time = self.rate_limit_seconds - elapsed
            if wait_time > 0:
                # Add small jitter to appear more human-like
                jitter = random.uniform(0, 0.5)
                time.sleep(wait_time + jitter)
        self._last_request_time = time.time()

    def is_duplicate(self, external_id: str) -> bool:
        """Check if content already exists in database.

        Args:
            external_id: Platform-specific unique identifier.

        Returns:
            True if content already scraped.
        """
        return self.db.raw_post_exists(self.source, external_id)

    @retry(
        retry=retry_if_exception_type((ConnectionError, TimeoutError, RateLimitError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1, max=10, jitter=2),
        reraise=True,
    )
    def _make_request(self, *args: Any, **kwargs: Any) -> Any:
        """Make a rate-limited request with retry logic.

        Subclasses should override _do_request() to implement actual request.
        """
        self._wait_for_rate_limit()
        return self._do_request(*args, **kwargs)

    @abstractmethod
    def _do_request(self, *args: Any, **kwargs: Any) -> Any:
        """Implement actual request logic in subclasses."""
        pass

    @abstractmethod
    def scrape(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> list[RawPost]:
        """Scrape content from the source.

        Args:
            days_back: Number of days to look back. Defaults to config value.
            max_items: Maximum items to scrape. Defaults to config value.

        Returns:
            List of RawPost objects (not yet saved to DB).
        """
        pass

    @abstractmethod
    def normalize(self, raw_post: RawPost) -> NormalizedContent:
        """Normalize raw post to standard format.

        Args:
            raw_post: Raw scraped data.

        Returns:
            Normalized content ready for analysis.
        """
        pass

    def scrape_and_store(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> tuple[int, int]:
        """Scrape content and store in database.

        Args:
            days_back: Number of days to look back.
            max_items: Maximum items to scrape.

        Returns:
            Tuple of (total_scraped, new_items) counts.
        """
        posts = self.scrape(days_back, max_items)
        total = len(posts)
        new_count = 0

        for post in posts:
            if not self.is_duplicate(post.external_id):
                post_id = self.db.upsert_raw_post(post)
                post.id = post_id

                # Normalize and store
                normalized = self.normalize(post)
                normalized.raw_post_id = post_id
                self.db.insert_normalized_content(normalized)
                new_count += 1

        return total, new_count

    def get_cutoff_date(self, days_back: Optional[int] = None) -> datetime:
        """Get the cutoff date for scraping.

        Args:
            days_back: Override days back from config.

        Returns:
            Datetime representing oldest content to scrape.
        """
        days = days_back or self.config.days_back
        return datetime.utcnow() - timedelta(days=days)

    def get_max_items(self, max_items: Optional[int] = None) -> int:
        """Get maximum items to scrape.

        Args:
            max_items: Override max items from config.

        Returns:
            Maximum number of items to scrape.
        """
        return max_items or self.config.max_items_per_source

    @staticmethod
    def calculate_engagement_score(
        source: Source,
        upvotes: int = 0,
        comments: int = 0,
        retweets: int = 0,
        likes: int = 0,
        points: int = 0,
        score: int = 0,
    ) -> int:
        """Calculate normalized engagement score (0-100).

        Formulas from data-model.md:
        - ProductHunt: min(100, upvotes / 10 + comments * 2)
        - Reddit: min(100, score / 50 + num_comments)
        - Twitter: min(100, likes / 10 + retweets * 2)
        - HackerNews: min(100, points / 5 + num_comments)

        Args:
            source: Source platform.
            upvotes: ProductHunt upvotes.
            comments: Number of comments.
            retweets: Twitter retweets.
            likes: Twitter likes.
            points: HackerNews points.
            score: Reddit score.

        Returns:
            Engagement score 0-100.
        """
        if source == Source.PRODUCTHUNT:
            raw = upvotes / 10 + comments * 2
        elif source == Source.REDDIT:
            raw = score / 50 + comments
        elif source == Source.TWITTER:
            raw = likes / 10 + retweets * 2
        elif source == Source.HACKERNEWS:
            raw = points / 5 + comments
        else:
            raw = 0

        return min(100, int(raw))

    @staticmethod
    def classify_content_type(
        source: Source,
        title: str = "",
        body: str = "",
        post_type: str = "",
    ) -> ContentType:
        """Classify content type based on text analysis.

        Args:
            source: Source platform.
            title: Content title.
            body: Content body.
            post_type: Platform-specific type (e.g., show_hn, ask_hn).

        Returns:
            Classified content type.
        """
        text = (title + " " + body).lower()

        # ProductHunt is always product launches
        if source == Source.PRODUCTHUNT:
            return ContentType.PRODUCT_LAUNCH

        # HackerNews Show HN is product launch
        if source == Source.HACKERNEWS and post_type == "show_hn":
            return ContentType.PRODUCT_LAUNCH

        # HackerNews Ask HN is usually user request
        if source == Source.HACKERNEWS and post_type == "ask_hn":
            return ContentType.USER_REQUEST

        # Keyword-based classification
        complaint_keywords = [
            "frustrated",
            "annoyed",
            "hate",
            "sucks",
            "broken",
            "bug",
            "issue",
            "problem with",
            "doesn't work",
            "worst",
            "terrible",
        ]
        request_keywords = [
            "looking for",
            "need",
            "want",
            "wish",
            "would be nice",
            "anyone know",
            "recommendation",
            "alternative to",
            "suggest",
            "help me find",
        ]
        feature_keywords = [
            "feature request",
            "should add",
            "please add",
            "would love",
            "missing feature",
            "needs",
            "should have",
        ]

        for keyword in complaint_keywords:
            if keyword in text:
                return ContentType.COMPLAINT

        for keyword in feature_keywords:
            if keyword in text:
                return ContentType.FEATURE_REQUEST

        for keyword in request_keywords:
            if keyword in text:
                return ContentType.USER_REQUEST

        # Default to discussion
        return ContentType.DISCUSSION
