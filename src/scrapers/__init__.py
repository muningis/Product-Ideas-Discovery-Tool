"""Scraper module with factory function."""

import os
from typing import Optional, Type

from ..config import ScrapingConfig
from ..storage.database import Database
from .base import BaseScraper, RateLimitError, ScraperError

# Import scrapers (will be populated as we implement them)
_SCRAPER_REGISTRY: dict[str, Type[BaseScraper]] = {}


def register_scraper(name: str, scraper_class: Type[BaseScraper]) -> None:
    """Register a scraper class.

    Args:
        name: Short name for the scraper (e.g., 'ph', 'reddit').
        scraper_class: Scraper class to register.
    """
    _SCRAPER_REGISTRY[name.lower()] = scraper_class


def get_scraper(
    source_name: str,
    config: ScrapingConfig,
    db: Database,
    focus_context: Optional[str] = None,
) -> BaseScraper:
    """Get a scraper instance by name.

    Args:
        source_name: Short name or full name of the source.
        config: Scraping configuration.
        db: Database instance.
        focus_context: Optional focus context for Perplexity scraper.

    Returns:
        Initialized scraper instance.

    Raises:
        ValueError: If source name is not recognized.
    """
    # Normalize source name
    name_map = {
        "ph": "producthunt",
        "producthunt": "producthunt",
        "reddit": "reddit",
        "twitter": "twitter",
        "x": "twitter",
        "hn": "hackernews",
        "hackernews": "hackernews",
        "perplexity": "perplexity",
    }

    normalized = name_map.get(source_name.lower())
    if normalized is None:
        raise ValueError(
            f"Unknown source: {source_name}. "
            f"Valid sources: {', '.join(name_map.keys())}"
        )

    scraper_class = _SCRAPER_REGISTRY.get(normalized)
    if scraper_class is None:
        raise ValueError(f"Scraper not implemented for: {normalized}")

    # Pass focus_context to Perplexity scraper
    if normalized == "perplexity" and focus_context:
        return scraper_class(config, db, focus_context=focus_context)

    return scraper_class(config, db)


def get_all_scrapers(
    config: ScrapingConfig,
    db: Database,
    focus_context: Optional[str] = None,
) -> dict[str, BaseScraper]:
    """Get all registered scrapers.

    Args:
        config: Scraping configuration.
        db: Database instance.
        focus_context: Optional focus context for Perplexity scraper.

    Returns:
        Dictionary of source name to scraper instance.
    """
    result = {}
    for name, scraper_class in _SCRAPER_REGISTRY.items():
        # Pass focus_context to Perplexity scraper
        if name == "perplexity" and focus_context:
            result[name] = scraper_class(config, db, focus_context=focus_context)
        else:
            result[name] = scraper_class(config, db)
    return result


def get_available_sources() -> list[str]:
    """Get list of available source names."""
    return list(_SCRAPER_REGISTRY.keys())


def parse_sources(sources_str: str) -> list[str]:
    """Parse sources string into list of source names.

    Args:
        sources_str: Comma-separated sources or 'all'.

    Returns:
        List of normalized source names.
    """
    if sources_str.lower() == "all":
        return get_available_sources()

    name_map = {
        "ph": "producthunt",
        "producthunt": "producthunt",
        "reddit": "reddit",
        "twitter": "twitter",
        "x": "twitter",
        "hn": "hackernews",
        "hackernews": "hackernews",
        "perplexity": "perplexity",
    }

    sources = []
    for s in sources_str.split(","):
        s = s.strip().lower()
        if s in name_map:
            normalized = name_map[s]
            if normalized not in sources:
                sources.append(normalized)

    return sources


# Import and register scrapers after they're implemented
def _register_all_scrapers() -> None:
    """Register all implemented scrapers."""
    try:
        from .producthunt import ProductHuntScraper

        register_scraper("producthunt", ProductHuntScraper)
    except ImportError:
        pass

    try:
        from .reddit import RedditScraper

        register_scraper("reddit", RedditScraper)
    except ImportError:
        pass

    try:
        from .twitter import TwitterScraper

        register_scraper("twitter", TwitterScraper)
    except ImportError:
        pass

    try:
        from .hackernews import HackerNewsScraper

        register_scraper("hackernews", HackerNewsScraper)
    except ImportError:
        pass

    # Conditionally register Perplexity if API key is set
    if os.environ.get("PERPLEXITY_API_KEY"):
        try:
            from .perplexity import PerplexityScraper

            register_scraper("perplexity", PerplexityScraper)
        except ImportError:
            pass


# Auto-register on import
_register_all_scrapers()


__all__ = [
    "BaseScraper",
    "ScraperError",
    "RateLimitError",
    "get_scraper",
    "get_all_scrapers",
    "get_available_sources",
    "parse_sources",
    "register_scraper",
]
