"""ProductHunt scraper using web scraping (GraphQL API requires OAuth)."""

from datetime import datetime
from typing import Any, Optional

import requests
from bs4 import BeautifulSoup

from ..config import ScrapingConfig
from ..storage.database import Database
from ..storage.models import NormalizedContent, RawPost, Source
from .base import BaseScraper, RateLimitError, ScraperError


class ProductHuntScraper(BaseScraper):
    """Scraper for ProductHunt products.

    Uses web scraping since GraphQL API requires OAuth application registration.
    Scrapes from the main page and time machine for historical data.
    """

    BASE_URL = "https://www.producthunt.com"
    TIME_MACHINE_URL = "https://www.producthunt.com/time-travel"

    def __init__(self, config: ScrapingConfig, db: Database):
        super().__init__(config, db)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "product-ideas-cli/1.0 (educational research tool)",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )

    @property
    def source(self) -> Source:
        return Source.PRODUCTHUNT

    @property
    def rate_limit_seconds(self) -> float:
        # ProductHunt needs slower rate limiting
        return max(2.5, self.config.rate_limit_seconds)

    def _do_request(self, url: str) -> requests.Response:
        """Make HTTP request to ProductHunt."""
        response = self.session.get(url, timeout=30)

        if response.status_code == 429:
            raise RateLimitError("ProductHunt rate limit exceeded")
        elif response.status_code != 200:
            raise ScraperError(
                f"ProductHunt request failed: {response.status_code}"
            )

        return response

    def _parse_product_page(self, html: str) -> list[dict[str, Any]]:
        """Parse products from HTML page."""
        soup = BeautifulSoup(html, "html.parser")
        products = []

        # Find product cards - ProductHunt uses data attributes
        for item in soup.select("[data-test='post-item']"):
            try:
                product = self._extract_product_from_card(item)
                if product:
                    products.append(product)
            except Exception:
                continue

        # Fallback: look for generic product sections
        if not products:
            for item in soup.select("article, .post-item, [class*='PostItem']"):
                try:
                    product = self._extract_product_from_generic(item)
                    if product:
                        products.append(product)
                except Exception:
                    continue

        return products

    def _extract_product_from_card(self, item: Any) -> Optional[dict[str, Any]]:
        """Extract product data from a card element."""
        # Get link and title
        link = item.select_one("a[href*='/posts/']")
        if not link:
            return None

        href = link.get("href", "")
        product_id = href.split("/posts/")[-1].split("?")[0] if "/posts/" in href else None
        if not product_id:
            return None

        # Get text content
        name_elem = item.select_one("h3, [class*='title'], [class*='name']")
        name = name_elem.get_text(strip=True) if name_elem else product_id

        tagline_elem = item.select_one("[class*='tagline'], [class*='description'], p")
        tagline = tagline_elem.get_text(strip=True) if tagline_elem else ""

        # Get upvotes
        upvote_elem = item.select_one(
            "[class*='upvote'], [class*='vote'], button[aria-label*='upvote']"
        )
        upvotes = 0
        if upvote_elem:
            text = upvote_elem.get_text(strip=True)
            try:
                upvotes = int("".join(filter(str.isdigit, text)) or "0")
            except ValueError:
                pass

        return {
            "product_id": product_id,
            "name": name,
            "tagline": tagline,
            "description": "",
            "url": f"{self.BASE_URL}/posts/{product_id}",
            "launch_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "upvotes": upvotes,
            "comments": [],
            "categories": [],
        }

    def _extract_product_from_generic(self, item: Any) -> Optional[dict[str, Any]]:
        """Extract product from generic HTML structure."""
        links = item.select("a[href]")
        for link in links:
            href = link.get("href", "")
            if "/posts/" in href:
                product_id = href.split("/posts/")[-1].split("?")[0]
                if product_id:
                    text = item.get_text(" ", strip=True)
                    parts = text.split()
                    name = " ".join(parts[:5]) if parts else product_id

                    return {
                        "product_id": product_id,
                        "name": name,
                        "tagline": "",
                        "description": "",
                        "url": f"{self.BASE_URL}/posts/{product_id}",
                        "launch_date": datetime.utcnow().strftime("%Y-%m-%d"),
                        "upvotes": 0,
                        "comments": [],
                        "categories": [],
                    }
        return None

    def scrape(
        self,
        days_back: Optional[int] = None,
        max_items: Optional[int] = None,
    ) -> list[RawPost]:
        """Scrape products from ProductHunt."""
        max_items = self.get_max_items(max_items)
        cutoff = self.get_cutoff_date(days_back)
        products: list[RawPost] = []
        seen_ids: set[str] = set()

        # Scrape main page
        try:
            response = self._make_request(self.BASE_URL)
            page_products = self._parse_product_page(response.text)

            for prod in page_products:
                if prod["product_id"] not in seen_ids:
                    seen_ids.add(prod["product_id"])
                    products.append(
                        RawPost(
                            source=self.source,
                            external_id=prod["product_id"],
                            data=prod,
                        )
                    )
                    if len(products) >= max_items:
                        break
        except Exception:
            pass  # Continue with other pages

        # Scrape leaderboard pages for more products
        for page in range(1, 5):  # First 4 pages
            if len(products) >= max_items:
                break

            try:
                url = f"{self.BASE_URL}/leaderboard/daily/2024/1/{page}"
                response = self._make_request(url)
                page_products = self._parse_product_page(response.text)

                for prod in page_products:
                    if prod["product_id"] not in seen_ids:
                        seen_ids.add(prod["product_id"])
                        products.append(
                            RawPost(
                                source=self.source,
                                external_id=prod["product_id"],
                                data=prod,
                            )
                        )
                        if len(products) >= max_items:
                            break
            except Exception:
                continue

        return products

    def normalize(self, raw_post: RawPost) -> NormalizedContent:
        """Normalize ProductHunt product to standard format."""
        data = raw_post.data

        # Calculate engagement score
        upvotes = data.get("upvotes", 0)
        num_comments = len(data.get("comments", []))
        engagement = self.calculate_engagement_score(
            self.source,
            upvotes=upvotes,
            comments=num_comments,
        )

        # Parse date
        created_at = None
        if data.get("launch_date"):
            try:
                created_at = datetime.strptime(data["launch_date"], "%Y-%m-%d")
            except ValueError:
                pass

        return NormalizedContent(
            raw_post_id=raw_post.id or 0,
            content_type=self.classify_content_type(self.source),
            title=data.get("name", ""),
            body=f"{data.get('tagline', '')} {data.get('description', '')}".strip(),
            engagement_score=engagement,
            source=self.source,
            external_url=data.get("url", ""),
            created_at=created_at,
        )
