"""Reddit scraper using JSON API."""

from datetime import datetime
from typing import Any, Optional

import requests

from ..config import ScrapingConfig
from ..storage.database import Database
from ..storage.models import NormalizedContent, RawPost, Source
from .base import BaseScraper, RateLimitError, ScraperError


class RedditScraper(BaseScraper):
    """Scraper for Reddit posts and comments.

    Uses the JSON API (appending .json to URLs) for unauthenticated access.
    """

    BASE_URL = "https://old.reddit.com"

    def __init__(self, config: ScrapingConfig, db: Database):
        super().__init__(config, db)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "product-ideas-cli/1.0 (educational research tool)",
                "Accept": "application/json",
            }
        )

    @property
    def source(self) -> Source:
        return Source.REDDIT

    def _do_request(self, url: str) -> requests.Response:
        """Make HTTP request to Reddit JSON API."""
        response = self.session.get(url, timeout=30)

        if response.status_code == 429:
            raise RateLimitError("Reddit rate limit exceeded")
        elif response.status_code != 200:
            raise ScraperError(f"Reddit request failed: {response.status_code}")

        return response

    def _get_subreddit_posts(
        self,
        subreddit: str,
        sort: str = "top",
        time_filter: str = "month",
        after: Optional[str] = None,
        limit: int = 100,
    ) -> tuple[list[dict[str, Any]], Optional[str]]:
        """Fetch posts from a subreddit.

        Args:
            subreddit: Subreddit name.
            sort: Sort method (top, hot, new).
            time_filter: Time filter for top (hour, day, week, month, year, all).
            after: Pagination cursor.
            limit: Number of posts to fetch.

        Returns:
            Tuple of (posts list, next page cursor).
        """
        url = f"{self.BASE_URL}/r/{subreddit}/{sort}.json"
        params = {"t": time_filter, "limit": min(limit, 100)}
        if after:
            params["after"] = after

        response = self._make_request(f"{url}?{'&'.join(f'{k}={v}' for k, v in params.items())}")
        data = response.json()

        posts = []
        next_after = None

        if "data" in data:
            children = data["data"].get("children", [])
            next_after = data["data"].get("after")

            for child in children:
                if child.get("kind") == "t3":  # Post
                    post_data = child.get("data", {})
                    posts.append(self._parse_post(post_data, subreddit))

        return posts, next_after

    def _parse_post(self, post_data: dict[str, Any], subreddit: str) -> dict[str, Any]:
        """Parse a Reddit post into our format."""
        # Convert Unix timestamp to ISO format
        created_utc = post_data.get("created_utc", 0)
        created_at = datetime.utcfromtimestamp(created_utc).isoformat()

        return {
            "post_id": post_data.get("id", ""),
            "subreddit": subreddit,
            "title": post_data.get("title", ""),
            "body": post_data.get("selftext", ""),
            "url": f"https://reddit.com{post_data.get('permalink', '')}",
            "score": post_data.get("score", 0),
            "num_comments": post_data.get("num_comments", 0),
            "comments": [],  # Could fetch separately if needed
            "flair": post_data.get("link_flair_text"),
            "created_at": created_at,
        }

    def scrape(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> list[RawPost]:
        """Scrape posts from configured subreddits."""
        max_items = self.get_max_items(max_items)
        cutoff = self.get_cutoff_date(days_back)
        subreddits = self.config.reddit.subreddits

        posts: list[RawPost] = []
        seen_ids: set[str] = set()

        # Calculate items per subreddit
        items_per_sub = max(10, max_items // len(subreddits))

        for subreddit in subreddits:
            if len(posts) >= max_items:
                break

            sub_posts = 0
            after = None

            while sub_posts < items_per_sub and len(posts) < max_items:
                try:
                    batch, after = self._get_subreddit_posts(
                        subreddit,
                        sort="top",
                        time_filter="month",
                        after=after,
                        limit=min(100, items_per_sub - sub_posts),
                    )

                    if not batch:
                        break

                    for post in batch:
                        post_id = post["post_id"]

                        # Skip duplicates
                        if post_id in seen_ids:
                            continue
                        seen_ids.add(post_id)

                        # Check date cutoff
                        try:
                            created = datetime.fromisoformat(post["created_at"])
                            if created < cutoff:
                                continue
                        except ValueError:
                            pass

                        posts.append(
                            RawPost(
                                source=self.source,
                                external_id=post_id,
                                data=post,
                            )
                        )
                        sub_posts += 1

                        if len(posts) >= max_items:
                            break

                    if not after:
                        break

                except Exception:
                    # Continue with next subreddit on error
                    break

        return posts

    def normalize(self, raw_post: RawPost) -> NormalizedContent:
        """Normalize Reddit post to standard format."""
        data = raw_post.data

        # Calculate engagement score
        score = data.get("score", 0)
        num_comments = data.get("num_comments", 0)
        engagement = self.calculate_engagement_score(
            self.source,
            score=score,
            comments=num_comments,
        )

        # Parse date
        created_at = None
        if data.get("created_at"):
            try:
                created_at = datetime.fromisoformat(data["created_at"])
            except ValueError:
                pass

        # Classify content type
        content_type = self.classify_content_type(
            self.source,
            title=data.get("title", ""),
            body=data.get("body", ""),
        )

        return NormalizedContent(
            raw_post_id=raw_post.id or 0,
            content_type=content_type,
            title=data.get("title", ""),
            body=data.get("body", ""),
            engagement_score=engagement,
            source=self.source,
            external_url=data.get("url", ""),
            created_at=created_at,
        )
