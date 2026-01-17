# Research: Perplexity Discovery Integration

**Feature**: 005-perplexity-discovery
**Date**: 2026-01-16

## Research Tasks

### 1. Scraper Architecture Integration

**Question**: How should Perplexity integrate with the existing scraper architecture given that it doesn't fit the traditional "scrape paginated content" pattern?

**Decision**: Create `PerplexityScraper` as an adapter that wraps existing `PerplexityClient`, implementing `BaseScraper` interface but with different semantics.

**Rationale**:
- Perplexity generates queries based on focus context, not paginating existing content
- The adapter pattern lets us reuse `PerplexityClient` (retry logic, API handling) while conforming to scraper registration
- `scrape()` will generate queries and return `WebSearchResult` wrapped as `RawPost`
- `normalize()` converts `WebSearchResult` to `NormalizedContent` with source=PERPLEXITY

**Alternatives Considered**:
1. **Separate command for Perplexity** - Rejected: Would fragment the discovery workflow and require separate analysis integration
2. **Direct integration in CLI** - Rejected: Would bypass the scraper registry and break "all sources" pattern
3. **Modify BaseScraper to be more generic** - Rejected: Over-engineering for a single use case

### 2. Query Generation Strategy

**Question**: How should focus-aware queries be generated for market research?

**Decision**: Use a predefined set of query templates that combine focus context with research angles.

**Rationale**:
- Default templates cover 5 research angles (FR-006): market trends, pain points, competitors, solutions, statistics
- Templates are string interpolations: `"{focus} market trends 2024"`, `"common problems with {focus}"`, etc.
- Custom templates via config allow user override (FR-007)
- Date range from `--days` is appended when relevant (FR-008)

**Query Template Design**:
```python
DEFAULT_QUERY_TEMPLATES = [
    "{focus} market size and trends",
    "common pain points and complaints about {focus}",
    "top competitors in {focus} space",
    "emerging solutions and startups in {focus}",
    "{focus} industry statistics and growth",
]
```

**Alternatives Considered**:
1. **AI-generated queries** - Rejected: Adds API call, complexity, and unpredictability
2. **Single generic query** - Rejected: Too broad, misses targeted research angles
3. **User-provided queries only** - Rejected: Poor default UX, requires user effort

### 3. Source Enum Extension

**Question**: How to add PERPLEXITY to the Source enum without breaking database schema?

**Decision**: Add `PERPLEXITY = "perplexity"` to Source enum and update database schema CHECK constraint.

**Rationale**:
- SQLite CHECK constraint needs updating: `CHECK(source IN ('producthunt', 'reddit', 'twitter', 'hackernews', 'perplexity'))`
- Migration adds the constraint alteration on `init_db()`
- Existing data is unaffected; new source value coexists with existing sources

**Migration Strategy**:
```python
def _migrate_db(self) -> None:
    # Existing migrations...
    # No actual migration needed for new enum value in SQLite
    # CHECK constraint is only enforced on INSERT, existing rows unaffected
```

**Alternatives Considered**:
1. **Separate table for Perplexity data** - Rejected: Fragments data, complicates analysis pipeline
2. **Generic "web_search" source** - Rejected: Less specific, harder to attribute

### 4. Auto-Detection for "all" Sources

**Question**: How to implement auto-include Perplexity in `--sources all` only when API key is set?

**Decision**: Modify `get_all_scrapers()` and `parse_sources()` to conditionally include Perplexity based on environment variable presence.

**Rationale**:
- Check `os.environ.get("PERPLEXITY_API_KEY")` at registration time
- If key exists, register `PerplexityScraper`; otherwise skip
- This is transparent to CLI—"all" just returns whatever is registered
- Explicit `--sources perplexity` still validates key and gives clear error

**Implementation**:
```python
def _register_all_scrapers() -> None:
    # ... existing scrapers ...

    # Perplexity: Only register if API key is available
    if os.environ.get("PERPLEXITY_API_KEY"):
        try:
            from .perplexity import PerplexityScraper
            register_scraper("perplexity", PerplexityScraper)
        except ImportError:
            pass
```

**Alternatives Considered**:
1. **Always register, fail at runtime** - Rejected: Unexpected errors when running "all"
2. **Config flag to enable** - Rejected: Extra friction, key presence is sufficient signal
3. **Warn but continue** - Rejected: Too noisy for users without Perplexity plans

### 5. API Usage Tracking (Observability)

**Question**: How to track and display Perplexity/Claude API usage in `status` command?

**Decision**: Store query counts in a new `api_usage` table, display totals in `status` output.

**Rationale**:
- Simple table: `api_usage(id, api_name, call_type, tokens_used, created_at)`
- Increment on each successful API call
- `status` command queries and aggregates by `api_name`
- Low overhead, provides useful cost visibility

**Schema**:
```sql
CREATE TABLE IF NOT EXISTS api_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    api_name TEXT NOT NULL CHECK(api_name IN ('perplexity', 'anthropic')),
    call_type TEXT,  -- 'search', 'chat', etc.
    tokens_used INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Alternatives Considered**:
1. **Log file parsing** - Rejected: Fragile, logs may rotate/delete
2. **In-memory counter only** - Rejected: Lost on restart, no historical view
3. **External metrics service** - Rejected: Over-engineering for CLI tool

### 6. Content Type Classification for Perplexity Results

**Question**: What ContentType should Perplexity results receive?

**Decision**: Classify based on query category, defaulting to `DISCUSSION`.

**Rationale**:
- Perplexity results are synthesized research, not direct user posts
- Map query categories to content types:
  - `market_trends` → `DISCUSSION`
  - `pain_points` → `COMPLAINT` (to surface in gap analysis)
  - `competitors` → `PRODUCT_LAUNCH`
  - `solutions` → `PRODUCT_LAUNCH`
  - `statistics` → `DISCUSSION`
- This enables cross-reference with user-generated content

**Alternatives Considered**:
1. **New content type "RESEARCH"** - Rejected: Complicates analysis pipeline, YAGNI
2. **Always DISCUSSION** - Rejected: Loses query intent signal

## Summary

All technical decisions have been made. No NEEDS CLARIFICATION items remain. The implementation follows existing patterns with minimal new abstractions:

| Component | Decision |
|-----------|----------|
| Architecture | Adapter wrapping PerplexityClient |
| Query Generation | Template interpolation with focus context |
| Source Enum | Add PERPLEXITY value, update CHECK constraint |
| Auto-detect | Conditional registration based on env var |
| Usage Tracking | New `api_usage` table |
| Content Types | Map from query category |
