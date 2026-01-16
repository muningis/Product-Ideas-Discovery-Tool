"""HackerNews scraper using Algolia Search API."""

from datetime import datetime
from typing import Any, Optional

import requests

from ..config import ScrapingConfig
from ..storage.database import Database
from ..storage.models import NormalizedContent, RawPost, Source
from .base import BaseScraper, RateLimitError, ScraperError


class HackerNewsScraper(BaseScraper):
    """Scraper for HackerNews stories using Algolia API.

    Uses the official Algolia HN Search API which provides:
    - Full-text search
    - Date filtering
    - Story type filtering (show_hn, ask_hn, story)
    """

    ALGOLIA_API = "https://hn.algolia.com/api/v1"

    def __init__(self, config: ScrapingConfig, db: Database):
        super().__init__(config, db)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "product-ideas-cli/1.0 (educational research tool)",
                "Accept": "application/json",
            }
        )
        self.min_points = config.hackernews.min_points

    @property
    def source(self) -> Source:
        return Source.HACKERNEWS

    def _do_request(self, url: str) -> requests.Response:
        """Make HTTP request to Algolia API."""
        response = self.session.get(url, timeout=30)

        if response.status_code == 429:
            raise RateLimitError("HackerNews API rate limit exceeded")
        elif response.status_code != 200:
            raise ScraperError(f"HackerNews API request failed: {response.status_code}")

        return response

    def _search_stories(
        self,
        tags: str = "story",
        query: str = "",
        page: int = 0,
        hits_per_page: int = 100,
        min_points: Optional[int] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Search HackerNews stories via Algolia API.

        Args:
            tags: Filter tags (story, show_hn, ask_hn, poll).
            query: Search query.
            page: Page number (0-indexed).
            hits_per_page: Results per page.
            min_points: Minimum points filter.

        Returns:
            Tuple of (stories list, total pages).
        """
        url = f"{self.ALGOLIA_API}/search_by_date"
        params = [
            f"tags={tags}",
            f"page={page}",
            f"hitsPerPage={hits_per_page}",
        ]

        if query:
            params.append(f"query={query}")

        if min_points is not None:
            params.append(f"numericFilters=points>{min_points}")

        full_url = f"{url}?{'&'.join(params)}"
        response = self._make_request(full_url)
        data = response.json()

        stories = []
        for hit in data.get("hits", []):
            stories.append(self._parse_story(hit))

        total_pages = data.get("nbPages", 0)
        return stories, total_pages

    def _parse_story(self, hit: dict[str, Any]) -> dict[str, Any]:
        """Parse Algolia hit into our story format."""
        # Determine story type
        story_type = "story"
        title = hit.get("title", "")
        if title.lower().startswith("show hn"):
            story_type = "show_hn"
        elif title.lower().startswith("ask hn"):
            story_type = "ask_hn"

        # Parse timestamp
        created_at = hit.get("created_at", "")
        if not created_at and hit.get("created_at_i"):
            created_at = datetime.utcfromtimestamp(hit["created_at_i"]).isoformat()

        return {
            "story_id": hit.get("objectID", ""),
            "type": story_type,
            "title": title,
            "url": hit.get("url"),
            "text": hit.get("story_text", ""),
            "author": hit.get("author", ""),
            "points": hit.get("points", 0),
            "num_comments": hit.get("num_comments", 0),
            "comments": [],  # Could fetch via item API if needed
            "created_at": created_at,
        }

    def scrape(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> list[RawPost]:
        """Scrape stories from HackerNews."""
        max_items = self.get_max_items(max_items)
        cutoff = self.get_cutoff_date(days_back)
        stories: list[RawPost] = []
        seen_ids: set[str] = set()

        # Search different story types
        story_types = [
            ("show_hn", ""),  # Show HN posts
            ("ask_hn", ""),   # Ask HN posts
            ("story", "startup"),  # Startup-related stories
            ("story", "side project"),
            ("story", "product"),
        ]

        items_per_type = max(10, max_items // len(story_types))

        for tags, query in story_types:
            if len(stories) >= max_items:
                break

            page = 0
            type_count = 0

            while type_count < items_per_type and len(stories) < max_items:
                try:
                    batch, total_pages = self._search_stories(
                        tags=tags,
                        query=query,
                        page=page,
                        hits_per_page=100,
                        min_points=self.min_points,
                    )

                    if not batch:
                        break

                    for story in batch:
                        story_id = str(story["story_id"])

                        # Skip duplicates
                        if story_id in seen_ids:
                            continue
                        seen_ids.add(story_id)

                        # Check date cutoff
                        try:
                            created = datetime.fromisoformat(
                                story["created_at"].replace("Z", "+00:00")
                            )
                            if created < cutoff:
                                continue
                        except (ValueError, TypeError):
                            pass

                        stories.append(
                            RawPost(
                                source=self.source,
                                external_id=story_id,
                                data=story,
                            )
                        )
                        type_count += 1

                        if len(stories) >= max_items:
                            break

                    page += 1
                    if page >= total_pages:
                        break

                except Exception:
                    break

        return stories

    def normalize(self, raw_post: RawPost) -> NormalizedContent:
        """Normalize HackerNews story to standard format."""
        data = raw_post.data

        # Calculate engagement score
        points = data.get("points", 0)
        num_comments = data.get("num_comments", 0)
        engagement = self.calculate_engagement_score(
            self.source,
            points=points,
            comments=num_comments,
        )

        # Parse date
        created_at = None
        if data.get("created_at"):
            try:
                created_at = datetime.fromisoformat(
                    data["created_at"].replace("Z", "+00:00")
                )
            except ValueError:
                pass

        # Classify content type based on story type
        content_type = self.classify_content_type(
            self.source,
            title=data.get("title", ""),
            body=data.get("text", ""),
            post_type=data.get("type", ""),
        )

        return NormalizedContent(
            raw_post_id=raw_post.id or 0,
            content_type=content_type,
            title=data.get("title", ""),
            body=data.get("text", ""),
            engagement_score=engagement,
            source=self.source,
            external_url=data.get("url") or f"https://news.ycombinator.com/item?id={data.get('story_id', '')}",
            created_at=created_at,
        )
