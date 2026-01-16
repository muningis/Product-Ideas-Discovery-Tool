# Research: Product Idea Discovery Tool

**Date**: 2026-01-16
**Feature**: 001-product-idea-discovery

## Overview

This document captures research findings for technical decisions in the Product Idea Discovery Tool. Each section addresses a specific unknown or dependency from the Technical Context.

---

## 1. ProductHunt Scraping

### Decision
Use ProductHunt's official GraphQL API (`https://api.producthunt.com/v2/`) as primary method, with web scraping via Playwright as fallback.

### Rationale
- Official API provides reliable, structured data access
- GraphQL allows fetching exactly the fields needed (products, comments, makers)
- Complexity-based rate limiting (6250 points/15min) is generous for our use case
- Web scraping fallback handles scenarios where API access is restricted

### Alternatives Considered
| Alternative | Why Rejected |
|-------------|--------------|
| Web scraping only | Higher risk of breakage, anti-bot detection |
| RSS feeds | Limited data, no comments or engagement metrics |

### Implementation Details
- Register application for OAuth credentials
- Use `gql` Python library for GraphQL queries
- Monitor `X-Rate-Limit-Remaining` header
- Rate limit: 2-3 second delays between requests
- Fallback: Playwright for JavaScript-rendered content

---

## 2. Reddit Scraping

### Decision
Use Reddit JSON endpoints (append `.json` to URLs) as primary method for simplicity; no OAuth required.

### Rationale
- JSON endpoint works without authentication for public data
- Simpler implementation than PRAW OAuth flow
- old.reddit.com provides lightweight, JS-free pages if needed
- Rate limit of ~10 req/min is sufficient for our batch scraping model

### Alternatives Considered
| Alternative | Why Rejected |
|-------------|--------------|
| PRAW with OAuth | Added complexity for credential management; overkill for public data |
| Web scraping HTML | More fragile, harder to parse than structured JSON |

### Implementation Details
- Use `requests` library with custom User-Agent
- Target: `https://old.reddit.com/r/{subreddit}/top.json?t=month`
- Custom User-Agent: `product-ideas-cli/1.0 (educational research tool)`
- Rate limit: 2-second delays between requests
- Parse JSON response directly (no HTML parsing needed)

---

## 3. Twitter/X Scraping

### Decision
Use `twscrape` library as primary method; Nitter instances as optional fallback.

### Rationale
- Nitter instances are unreliable after X's 2024 restrictions
- twscrape is actively maintained and works with current X restrictions
- Account-based authentication is required but manageable
- This is the highest-risk scraper; system designed to work with 2+ sources if Twitter fails

### Alternatives Considered
| Alternative | Why Rejected |
|-------------|--------------|
| Nitter only | Most instances offline or unreliable |
| Official X API | Prohibitively expensive ($100+/month) |
| TWINT | Outdated and broken since 2023 |

### Implementation Details
- Install `twscrape` from PyPI
- Requires registered X account credentials (store in env vars)
- Implement account rotation if multiple accounts available
- Nitter fallback instances: xcancel.com, nitter.poast.org
- Rate limit: Variable delays (3-5 seconds) to appear human-like
- **Risk mitigation**: Minimum 2 sources required (FR-025) means Twitter failure doesn't block analysis

---

## 4. HackerNews Scraping

### Decision
Use Algolia HN Search API (`https://hn.algolia.com/api/v1/`) exclusively.

### Rationale
- Official, free, no authentication required
- Powerful search and filtering capabilities
- Supports date ranges, story types, sorting
- More suitable than Firebase API for our search-based use case

### Alternatives Considered
| Alternative | Why Rejected |
|-------------|--------------|
| Firebase API | No search capability; have to fetch all items individually |
| Web scraping | Unnecessary when official API exists |

### Implementation Details
- Direct `requests` calls to REST endpoints
- Search endpoint: `/search_by_date` for chronological results
- Query params: `tags=show_hn,ask_hn`, `numericFilters=points>5`
- Rate limit: 2-second delays (no explicit limit, but respectful usage)
- Pagination: `page` and `hitsPerPage` parameters

---

## 5. AI Client (Anthropic)

### Decision
Use official Anthropic Python SDK with Claude claude-sonnet-4-20250514 model.

### Rationale
- Spec requires AI analysis with extended thinking
- Anthropic SDK is well-maintained and supports all needed features
- Claude claude-sonnet-4-20250514 balances cost and capability for summarization/analysis
- SDK handles rate limiting and retries

### Implementation Details
- Install `anthropic` from PyPI
- Credential: `ANTHROPIC_API_KEY` environment variable (per FR-026)
- Model: `claude-sonnet-4-20250514` for analysis pipeline
- Batch size: 30 items per API call to stay within token limits
- Implement exponential backoff for rate limits (FR-021)

---

## 6. Local Storage (SQLite)

### Decision
Use SQLite via `sqlite-utils` library for all local storage.

### Rationale
- Single-file database, no setup required
- sqlite-utils provides Pythonic interface with JSON support
- Sufficient for single-user CLI tool with ~1GB data
- Built-in support for upsert (deduplication per FR-007)

### Implementation Details
- Database file: `~/.product-ideas/data.db` (user-configurable)
- Tables: `raw_posts`, `normalized_content`, `analysis_cache`, `analysis_runs`
- JSON columns for flexible schema storage
- Indexes on `(source, external_id)` for deduplication

---

## 7. CLI Framework

### Decision
Use Typer with Rich for CLI interface and terminal UI.

### Rationale
- Typer provides automatic help generation, argument parsing
- Rich enables progress bars, tables, styled output (FR-019)
- Both are actively maintained and widely used
- Simpler than Click alone for type-annotated commands

### Implementation Details
- Commands: `run`, `scrape`, `analyze`, `generate`, `status`, `cache`, `export`
- Rich Progress for long-running operations
- Rich Console for formatted output
- JSON output via `--json` flag (FR-020)

---

## 8. Configuration Management

### Decision
Use PyYAML for YAML config files; environment variables for credentials.

### Rationale
- YAML is human-readable for scraping settings, subreddits, etc.
- Env vars for credentials follow twelve-factor app principles (FR-026)
- Pydantic Settings for validation and type coercion

### Implementation Details
- Config file: `~/.product-ideas/config.yaml` or `./config.yaml`
- Env vars: `ANTHROPIC_API_KEY`, `TWITTER_USERNAME`, `TWITTER_PASSWORD`
- Pydantic BaseSettings with YAML source and env source
- Default values in code; config file optional

---

## 9. Error Handling & Retry Logic

### Decision
Use Tenacity library for retry logic with exponential backoff.

### Rationale
- FR-021 requires exponential backoff with jitter
- Tenacity is battle-tested, supports async, configurable
- Cleaner than manual retry loops

### Implementation Details
- Retry on: ConnectionError, Timeout, RateLimitError, 429/503 responses
- Max retries: 3 per request
- Backoff: Exponential with jitter (1s, 2s, 4s + random)
- Log each retry attempt for observability

---

## Summary: Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Language | Python | 3.11+ |
| CLI | Typer + Rich | Latest |
| HTTP | Requests | 2.31+ |
| Browser automation | Playwright | 1.40+ (optional) |
| AI | Anthropic SDK | 0.18+ |
| Database | SQLite via sqlite-utils | 3.35+ |
| Config | PyYAML + Pydantic | Latest |
| Retry | Tenacity | 8.2+ |
| Testing | pytest + pytest-asyncio | 7.4+ |
| Twitter | twscrape | Latest |

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Twitter/X scraping breaks | High | Medium | Minimum 2 sources required; Twitter optional |
| ProductHunt API changes | Low | Medium | Playwright fallback for web scraping |
| Reddit rate limiting | Medium | Low | 2s delays; unauthenticated endpoint is sufficient |
| AI API costs | Medium | Low | Caching (FR-010) reduces repeat calls by 50%+ |
| Nitter instances offline | High | Low | Primary method is twscrape; Nitter is fallback |

---

## Next Steps

All NEEDS CLARIFICATION items resolved. Proceeding to Phase 1:
1. Generate `data-model.md` with entity definitions
2. Create `contracts/` with API schemas
3. Write `quickstart.md` for user onboarding
