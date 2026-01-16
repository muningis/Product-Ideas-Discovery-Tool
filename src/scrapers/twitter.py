"""Twitter/X scraper using Nitter instances (twscrape requires account setup)."""

from datetime import datetime
from typing import Any, Optional

import requests
from bs4 import BeautifulSoup

from ..config import ScrapingConfig
from ..storage.database import Database
from ..storage.models import NormalizedContent, RawPost, Source
from .base import BaseScraper, RateLimitError, ScraperError


class TwitterScraper(BaseScraper):
    """Scraper for Twitter/X posts via Nitter instances.

    Uses Nitter (open-source Twitter frontend) for scraping without authentication.
    Falls back to multiple Nitter instances if one fails.
    """

    SEARCH_TERMS = [
        "need app",
        "looking for app",
        "wish there was",
        "why isn't there",
        "someone build",
        "side project idea",
        "saas idea",
        "product idea",
    ]

    def __init__(self, config: ScrapingConfig, db: Database):
        super().__init__(config, db)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )
        self.nitter_instances = config.twitter.nitter_instances

    @property
    def source(self) -> Source:
        return Source.TWITTER

    @property
    def rate_limit_seconds(self) -> float:
        # Twitter/Nitter needs variable delays
        return max(3.0, self.config.rate_limit_seconds)

    def _do_request(self, url: str) -> requests.Response:
        """Make HTTP request to Nitter instance."""
        response = self.session.get(url, timeout=30, allow_redirects=True)

        if response.status_code == 429:
            raise RateLimitError("Nitter rate limit exceeded")
        elif response.status_code != 200:
            raise ScraperError(f"Nitter request failed: {response.status_code}")

        return response

    def _try_nitter_instances(self, path: str) -> Optional[requests.Response]:
        """Try multiple Nitter instances until one works."""
        for instance in self.nitter_instances:
            try:
                url = f"https://{instance}{path}"
                response = self._make_request(url)
                if response.status_code == 200:
                    return response
            except Exception:
                continue
        return None

    def _parse_tweets(self, html: str, instance: str) -> list[dict[str, Any]]:
        """Parse tweets from Nitter HTML."""
        soup = BeautifulSoup(html, "html.parser")
        tweets = []

        for item in soup.select(".timeline-item, .tweet-body"):
            try:
                tweet = self._extract_tweet(item, instance)
                if tweet:
                    tweets.append(tweet)
            except Exception:
                continue

        return tweets

    def _extract_tweet(self, item: Any, instance: str) -> Optional[dict[str, Any]]:
        """Extract tweet data from HTML element."""
        # Get tweet link for ID
        link = item.select_one("a.tweet-link, a[href*='/status/']")
        if not link:
            return None

        href = link.get("href", "")
        tweet_id = None
        author_handle = ""

        if "/status/" in href:
            parts = href.split("/status/")
            if len(parts) >= 2:
                tweet_id = parts[1].split("/")[0].split("#")[0]
                author_handle = parts[0].split("/")[-1]

        if not tweet_id:
            return None

        # Get author name
        author_elem = item.select_one(".fullname, .username")
        author_name = author_elem.get_text(strip=True) if author_elem else author_handle

        # Get tweet text
        content_elem = item.select_one(".tweet-content, .tweet-text")
        text = content_elem.get_text(strip=True) if content_elem else ""

        # Get engagement metrics
        stats = item.select(".tweet-stat, .icon-container")
        likes = 0
        retweets = 0
        replies = 0

        for stat in stats:
            stat_text = stat.get_text(strip=True).lower()
            try:
                num = int("".join(filter(str.isdigit, stat_text)) or "0")
                if "like" in stat_text or "heart" in stat.get("class", []):
                    likes = num
                elif "retweet" in stat_text or "rt" in stat_text:
                    retweets = num
                elif "repl" in stat_text or "comment" in stat_text:
                    replies = num
            except (ValueError, TypeError):
                pass

        # Get date
        date_elem = item.select_one(".tweet-date a, time")
        created_at = datetime.utcnow().isoformat()
        if date_elem:
            if date_elem.get("datetime"):
                created_at = date_elem.get("datetime", created_at)
            elif date_elem.get("title"):
                # Try to parse Nitter date format
                try:
                    created_at = date_elem.get("title", created_at)
                except Exception:
                    pass

        # Extract hashtags
        hashtags = []
        for hashtag in item.select("a[href*='/hashtag/']"):
            tag = hashtag.get_text(strip=True).lstrip("#")
            if tag:
                hashtags.append(tag)

        return {
            "tweet_id": tweet_id,
            "author_handle": author_handle.lstrip("@"),
            "author_name": author_name,
            "text": text,
            "url": f"https://twitter.com/{author_handle}/status/{tweet_id}",
            "likes": likes,
            "retweets": retweets,
            "replies_count": replies,
            "replies": [],
            "hashtags": hashtags,
            "created_at": created_at,
        }

    def scrape(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> list[RawPost]:
        """Scrape tweets from Nitter instances."""
        max_items = self.get_max_items(max_items)
        tweets: list[RawPost] = []
        seen_ids: set[str] = set()

        items_per_term = max(5, max_items // len(self.SEARCH_TERMS))

        for search_term in self.SEARCH_TERMS:
            if len(tweets) >= max_items:
                break

            # URL encode search term
            encoded_term = search_term.replace(" ", "+")
            path = f"/search?f=tweets&q={encoded_term}"

            for instance in self.nitter_instances:
                if len(tweets) >= max_items:
                    break

                try:
                    url = f"https://{instance}{path}"
                    response = self._make_request(url)
                    page_tweets = self._parse_tweets(response.text, instance)

                    for tweet in page_tweets:
                        tweet_id = tweet["tweet_id"]
                        if tweet_id not in seen_ids:
                            seen_ids.add(tweet_id)
                            tweets.append(
                                RawPost(
                                    source=self.source,
                                    external_id=tweet_id,
                                    data=tweet,
                                )
                            )

                            if len(tweets) >= max_items:
                                break

                    # Found tweets from this instance, no need to try others
                    if page_tweets:
                        break

                except Exception:
                    continue

        return tweets

    def normalize(self, raw_post: RawPost) -> NormalizedContent:
        """Normalize tweet to standard format."""
        data = raw_post.data

        # Calculate engagement score
        likes = data.get("likes", 0)
        retweets = data.get("retweets", 0)
        engagement = self.calculate_engagement_score(
            self.source,
            likes=likes,
            retweets=retweets,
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

        # Classify content type
        content_type = self.classify_content_type(
            self.source,
            body=data.get("text", ""),
        )

        return NormalizedContent(
            raw_post_id=raw_post.id or 0,
            content_type=content_type,
            title="",  # Tweets don't have titles
            body=data.get("text", ""),
            engagement_score=engagement,
            source=self.source,
            external_url=data.get("url", ""),
            created_at=created_at,
        )
