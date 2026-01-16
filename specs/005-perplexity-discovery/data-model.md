# Data Model: Perplexity Discovery Integration

**Feature**: 005-perplexity-discovery
**Date**: 2026-01-16

## Entity Changes

### 1. Source Enum Extension

**File**: `src/storage/models.py`

```python
class Source(str, Enum):
    """Supported data sources."""

    PRODUCTHUNT = "producthunt"
    REDDIT = "reddit"
    TWITTER = "twitter"
    HACKERNEWS = "hackernews"
    PERPLEXITY = "perplexity"  # NEW
```

### 2. Query Category Enum (New)

**File**: `src/storage/models.py`

```python
class QueryCategory(str, Enum):
    """Perplexity query categories for research angles."""

    MARKET_TRENDS = "market_trends"
    PAIN_POINTS = "pain_points"
    COMPETITORS = "competitors"
    SOLUTIONS = "solutions"
    STATISTICS = "statistics"
```

### 3. PerplexityQuery Entity (New)

**File**: `src/storage/models.py`

```python
class PerplexityQuery(BaseModel):
    """Generated search query for Perplexity scraping."""

    query_text: str
    focus_context: str
    category: QueryCategory
    date_range_days: Optional[int] = None
    template_used: Optional[str] = None
```

**Attributes**:
- `query_text`: The actual query string sent to Perplexity
- `focus_context`: The focus description used to generate the query
- `category`: Research angle (market_trends, pain_points, etc.)
- `date_range_days`: Days parameter from CLI (e.g., 90)
- `template_used`: The template string used (for debugging)

### 4. API Usage Entity (New)

**File**: `src/storage/models.py`

```python
class APIUsage(BaseModel):
    """Tracks API call statistics for observability."""

    id: Optional[int] = None
    api_name: str  # 'perplexity' or 'anthropic'
    call_type: Optional[str] = None  # 'search', 'chat', etc.
    tokens_used: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}
```

### 5. Configuration Extension

**File**: `src/config.py`

```python
class PerplexityConfig(BaseModel):
    """Perplexity scraping configuration."""

    queries_per_run: int = Field(default=5, ge=1, le=10)
    query_templates: Optional[list[str]] = None  # Custom templates override defaults
    enabled: bool = True  # Can be disabled even if API key is set


class ScrapingConfig(BaseModel):
    """Scraping configuration."""

    days_back: int = 90
    rate_limit_seconds: float = 2.0
    max_items_per_source: int = 500
    reddit: RedditConfig = Field(default_factory=RedditConfig)
    twitter: TwitterConfig = Field(default_factory=TwitterConfig)
    producthunt: ProductHuntConfig = Field(default_factory=ProductHuntConfig)
    hackernews: HackerNewsConfig = Field(default_factory=HackerNewsConfig)
    perplexity: PerplexityConfig = Field(default_factory=PerplexityConfig)  # NEW
```

## Database Schema Changes

### 1. Update raw_posts CHECK Constraint

**File**: `src/storage/database.py`

```sql
-- Raw scraped data (updated CHECK)
CREATE TABLE IF NOT EXISTS raw_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL CHECK(source IN ('producthunt', 'reddit', 'twitter', 'hackernews', 'perplexity')),
    external_id TEXT NOT NULL,
    data JSON NOT NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, external_id)
);
```

### 2. New api_usage Table

**File**: `src/storage/database.py`

```sql
-- API usage tracking for observability
CREATE TABLE IF NOT EXISTS api_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    api_name TEXT NOT NULL CHECK(api_name IN ('perplexity', 'anthropic')),
    call_type TEXT,
    tokens_used INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_api_usage_name ON api_usage(api_name);
CREATE INDEX IF NOT EXISTS idx_api_usage_created ON api_usage(created_at);
```

## Data Flow

### Perplexity Scraping Flow

```
1. CLI: product-ideas scrape --sources perplexity --focus "dev tools"
   │
   ▼
2. PerplexityScraper.scrape(focus_context, days_back)
   │
   ├── Generate PerplexityQuery[] using templates + focus
   │
   ▼
3. For each query:
   │
   ├── PerplexityClient.search(query_text) → WebSearchResult
   │
   ├── Record API usage → api_usage table
   │
   ▼
4. Convert WebSearchResult[] → RawPost[]
   │
   ├── source = PERPLEXITY
   ├── external_id = hash(query_text + timestamp)
   ├── data = WebSearchResult.model_dump()
   │
   ▼
5. Store raw_posts, normalize to normalized_content
   │
   └── content_type = map_from_category(query.category)
```

### Content Type Mapping

| Query Category | Content Type |
|---------------|--------------|
| MARKET_TRENDS | DISCUSSION |
| PAIN_POINTS | COMPLAINT |
| COMPETITORS | PRODUCT_LAUNCH |
| SOLUTIONS | PRODUCT_LAUNCH |
| STATISTICS | DISCUSSION |

## Validation Rules

### PerplexityConfig Validation

- `queries_per_run`: 1-10 (integer)
- `query_templates`: If provided, must be non-empty list of strings containing `{focus}` placeholder
- `enabled`: boolean

### PerplexityQuery Validation

- `query_text`: Non-empty string, max 500 characters
- `focus_context`: Non-empty string, max 1000 characters
- `category`: Must be valid QueryCategory enum value

### WebSearchResult Storage

- `external_id` generation: `hashlib.sha256(f"{query}:{timestamp}".encode()).hexdigest()[:16]`
- Deduplication: Same query text within same hour = duplicate

## Engagement Score for Perplexity

Since Perplexity results don't have traditional engagement metrics, the score is derived from result quality:

```python
def calculate_perplexity_engagement(result: WebSearchResult) -> int:
    """Calculate engagement score for Perplexity results.

    Score based on:
    - Number of citations (each = +10, max 50)
    - Number of extracted facts (each = +5, max 30)
    - Relevance score (0-1 scaled to 0-20)
    """
    citation_score = min(50, len(result.citations) * 10)
    fact_score = min(30, len(result.extracted_facts) * 5)
    relevance_score = int(result.relevance_score * 20)
    return min(100, citation_score + fact_score + relevance_score)
```
