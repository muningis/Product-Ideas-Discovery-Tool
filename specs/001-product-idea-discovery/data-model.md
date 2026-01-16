# Data Model: Product Idea Discovery Tool

**Date**: 2026-01-16
**Feature**: 001-product-idea-discovery

## Overview

This document defines the data entities, their attributes, relationships, and validation rules for the Product Idea Discovery Tool. All entities are stored in a local SQLite database.

---

## Entity Relationship Diagram

```
┌─────────────────┐       ┌────────────────────┐
│   RawPost       │       │  NormalizedContent │
│─────────────────│       │────────────────────│
│ id (PK)         │◄──────│ raw_post_id (FK)   │
│ source          │       │ id (PK)            │
│ external_id     │       │ content_type       │
│ data (JSON)     │       │ title              │
│ scraped_at      │       │ body               │
└─────────────────┘       │ engagement_score   │
                          │ source             │
                          │ external_url       │
                          │ created_at         │
                          │ processed_at       │
                          └────────────────────┘

┌─────────────────┐       ┌────────────────────┐
│  AnalysisCache  │       │   AnalysisRun      │
│─────────────────│       │────────────────────│
│ id (PK)         │       │ id (PK)            │
│ stage           │       │ run_id (UNIQUE)    │
│ input_hash      │       │ date_range_start   │
│ output (JSON)   │       │ date_range_end     │
│ model_used      │       │ sources_used (JSON)│
│ tokens_used     │       │ final_output_path  │
│ created_at      │       │ status             │
└─────────────────┘       │ created_at         │
                          │ completed_at       │
                          └────────────────────┘

┌─────────────────┐       ┌────────────────────┐
│   MarketGap     │       │  ProductProposal   │
│─────────────────│       │────────────────────│
│ (in-memory)     │◄──────│ (in-memory)        │
│ gap_id          │       │ proposal_id        │
│ description     │       │ gap_id (FK)        │
│ demand_signal   │       │ problem_statement  │
│ competitive_... │       │ solution_approach  │
│ evidence (JSON) │       │ evidence_refs      │
└─────────────────┘       │ template_content   │
                          └────────────────────┘
```

---

## Entities

### 1. RawPost

Stores raw scraped content from each source platform.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTO | Internal unique identifier |
| `source` | TEXT | NOT NULL, CHECK(source IN ('producthunt', 'reddit', 'twitter', 'hackernews')) | Source platform identifier |
| `external_id` | TEXT | NOT NULL | Platform-specific unique ID (e.g., Reddit post ID, HN story ID) |
| `data` | JSON | NOT NULL | Raw scraped data as JSON (schema varies by source) |
| `scraped_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | When the content was scraped |

**Unique Constraint**: `UNIQUE(source, external_id)` - Prevents duplicate scraping

**Indexes**:
- `idx_raw_posts_source` on `source`
- `idx_raw_posts_scraped_at` on `scraped_at`

**Source-Specific JSON Schemas**:

#### ProductHunt RawPost.data
```json
{
  "product_id": "string",
  "name": "string",
  "tagline": "string",
  "description": "string",
  "url": "string",
  "launch_date": "ISO-8601",
  "upvotes": "number",
  "comments": [
    {
      "author": "string",
      "text": "string",
      "is_maker": "boolean",
      "created_at": "ISO-8601"
    }
  ],
  "categories": ["string"]
}
```

#### Reddit RawPost.data
```json
{
  "post_id": "string",
  "subreddit": "string",
  "title": "string",
  "body": "string",
  "url": "string",
  "score": "number",
  "num_comments": "number",
  "comments": [
    {
      "author": "string",
      "text": "string",
      "score": "number",
      "created_at": "ISO-8601"
    }
  ],
  "flair": "string|null",
  "created_at": "ISO-8601"
}
```

#### Twitter RawPost.data
```json
{
  "tweet_id": "string",
  "author_handle": "string",
  "author_name": "string",
  "text": "string",
  "url": "string",
  "likes": "number",
  "retweets": "number",
  "replies_count": "number",
  "replies": [
    {
      "author_handle": "string",
      "text": "string",
      "likes": "number"
    }
  ],
  "hashtags": ["string"],
  "created_at": "ISO-8601"
}
```

#### HackerNews RawPost.data
```json
{
  "story_id": "number",
  "type": "story|ask_hn|show_hn",
  "title": "string",
  "url": "string|null",
  "text": "string|null",
  "author": "string",
  "points": "number",
  "num_comments": "number",
  "comments": [
    {
      "id": "number",
      "author": "string",
      "text": "string",
      "children": ["recursive"]
    }
  ],
  "created_at": "ISO-8601"
}
```

---

### 2. NormalizedContent

Standardized content extracted from raw posts for analysis.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTO | Internal unique identifier |
| `raw_post_id` | INTEGER | REFERENCES raw_posts(id) | Link to source raw post |
| `content_type` | TEXT | NOT NULL, CHECK(content_type IN ('product_launch', 'user_request', 'complaint', 'feature_request', 'discussion')) | Categorized content type |
| `title` | TEXT | | Extracted title or headline |
| `body` | TEXT | | Main content text |
| `engagement_score` | INTEGER | CHECK(engagement_score BETWEEN 0 AND 100) | Normalized engagement (0-100) |
| `source` | TEXT | NOT NULL | Source platform (denormalized for query efficiency) |
| `external_url` | TEXT | | Original URL for reference |
| `created_at` | TIMESTAMP | | When the original content was created |
| `processed_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | When normalization occurred |

**Indexes**:
- `idx_normalized_source` on `source`
- `idx_normalized_type` on `content_type`
- `idx_normalized_engagement` on `engagement_score`

**Engagement Score Calculation**:
- ProductHunt: `min(100, upvotes / 10 + comments * 2)`
- Reddit: `min(100, score / 50 + num_comments)`
- Twitter: `min(100, likes / 10 + retweets * 2)`
- HackerNews: `min(100, points / 5 + num_comments)`

---

### 3. AnalysisCache

Caches AI analysis responses to avoid redundant API calls (FR-010).

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTO | Internal unique identifier |
| `stage` | TEXT | NOT NULL, CHECK(stage IN ('summarize', 'cross_reference', 'validate', 'gaps', 'proposal')) | Pipeline stage identifier |
| `input_hash` | TEXT | NOT NULL | SHA-256 hash of input data |
| `output` | JSON | NOT NULL | AI response stored as JSON |
| `model_used` | TEXT | | AI model identifier (e.g., 'claude-sonnet-4-20250514') |
| `tokens_used` | INTEGER | | Total tokens consumed |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | When cached |

**Unique Constraint**: `UNIQUE(stage, input_hash)` - One cache entry per stage+input combination

**Indexes**:
- `idx_cache_stage_hash` on `(stage, input_hash)`

**Cache Invalidation**: Cache entries are valid until:
- User runs `product-ideas cache clear`
- Input data changes (different hash)
- Model version changes (optional: check model_used)

---

### 4. AnalysisRun

Tracks execution history of analysis runs (FR-011).

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTO | Internal unique identifier |
| `run_id` | TEXT | UNIQUE, NOT NULL | UUID for this run |
| `date_range_start` | DATE | | Start of scraped data range |
| `date_range_end` | DATE | | End of scraped data range |
| `sources_used` | JSON | | Array of sources included |
| `final_output_path` | TEXT | | Path to generated report |
| `status` | TEXT | DEFAULT 'in_progress', CHECK(status IN ('in_progress', 'completed', 'failed', 'cancelled')) | Run status |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | When run started |
| `completed_at` | TIMESTAMP | | When run finished |

**Indexes**:
- `idx_runs_status` on `status`
- `idx_runs_created` on `created_at`

**State Transitions**:
```
in_progress → completed  (successful completion)
in_progress → failed     (error during execution)
in_progress → cancelled  (user interruption)
```

---

### 5. MarketGap (In-Memory)

Identified market opportunities. Not persisted to database; generated during analysis and included in output report.

| Field | Type | Description |
|-------|------|-------------|
| `gap_id` | string | Generated UUID |
| `description` | string | Human-readable gap description |
| `demand_signal` | enum('high', 'medium', 'low') | Strength of market demand |
| `competitive_landscape` | string | Analysis of existing solutions |
| `evidence` | object | Source evidence keyed by platform |

**Evidence Structure**:
```json
{
  "producthunt": ["quote1", "quote2"],
  "reddit": ["quote1"],
  "twitter": ["quote1", "quote2", "quote3"],
  "hackernews": ["quote1"]
}
```

---

### 6. ProductProposal (In-Memory)

Generated product proposals. Not persisted; rendered to markdown output.

| Field | Type | Description |
|-------|------|-------------|
| `proposal_id` | string | Generated UUID |
| `gap_id` | string | Reference to MarketGap |
| `problem_statement` | string | Clear problem definition |
| `solution_approach` | string | Proposed solution |
| `evidence_refs` | array | References to source evidence |
| `template_content` | string | Filled template markdown |

---

## Validation Rules

### RawPost Validation
- `source` must be one of: `producthunt`, `reddit`, `twitter`, `hackernews`
- `external_id` must be non-empty string
- `data` must be valid JSON matching source-specific schema
- Combination of `(source, external_id)` must be unique

### NormalizedContent Validation
- `content_type` must be one of: `product_launch`, `user_request`, `complaint`, `feature_request`, `discussion`
- `engagement_score` must be integer 0-100
- `raw_post_id` must reference existing RawPost

### AnalysisCache Validation
- `stage` must be one of: `summarize`, `cross_reference`, `validate`, `gaps`, `proposal`
- `input_hash` must be 64-character hex string (SHA-256)
- `output` must be valid JSON

### AnalysisRun Validation
- `run_id` must be valid UUID
- `status` transitions must follow state machine
- `completed_at` must be NULL if status is `in_progress`

---

## SQL Schema

```sql
-- Raw scraped data
CREATE TABLE raw_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL CHECK(source IN ('producthunt', 'reddit', 'twitter', 'hackernews')),
    external_id TEXT NOT NULL,
    data JSON NOT NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, external_id)
);

CREATE INDEX idx_raw_posts_source ON raw_posts(source);
CREATE INDEX idx_raw_posts_scraped_at ON raw_posts(scraped_at);

-- Normalized and deduplicated content
CREATE TABLE normalized_content (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_post_id INTEGER REFERENCES raw_posts(id),
    content_type TEXT NOT NULL CHECK(content_type IN ('product_launch', 'user_request', 'complaint', 'feature_request', 'discussion')),
    title TEXT,
    body TEXT,
    engagement_score INTEGER CHECK(engagement_score BETWEEN 0 AND 100),
    source TEXT NOT NULL,
    external_url TEXT,
    created_at TIMESTAMP,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_normalized_source ON normalized_content(source);
CREATE INDEX idx_normalized_type ON normalized_content(content_type);
CREATE INDEX idx_normalized_engagement ON normalized_content(engagement_score);

-- AI analysis cache
CREATE TABLE analysis_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stage TEXT NOT NULL CHECK(stage IN ('summarize', 'cross_reference', 'validate', 'gaps', 'proposal')),
    input_hash TEXT NOT NULL,
    output JSON NOT NULL,
    model_used TEXT,
    tokens_used INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stage, input_hash)
);

CREATE INDEX idx_cache_stage_hash ON analysis_cache(stage, input_hash);

-- Analysis run history
CREATE TABLE analysis_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT UNIQUE NOT NULL,
    date_range_start DATE,
    date_range_end DATE,
    sources_used JSON,
    final_output_path TEXT,
    status TEXT DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed', 'failed', 'cancelled')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX idx_runs_status ON analysis_runs(status);
CREATE INDEX idx_runs_created ON analysis_runs(created_at);
```

---

## Pydantic Models (Python)

```python
from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field

class Source(str, Enum):
    PRODUCTHUNT = "producthunt"
    REDDIT = "reddit"
    TWITTER = "twitter"
    HACKERNEWS = "hackernews"

class ContentType(str, Enum):
    PRODUCT_LAUNCH = "product_launch"
    USER_REQUEST = "user_request"
    COMPLAINT = "complaint"
    FEATURE_REQUEST = "feature_request"
    DISCUSSION = "discussion"

class AnalysisStage(str, Enum):
    SUMMARIZE = "summarize"
    CROSS_REFERENCE = "cross_reference"
    VALIDATE = "validate"
    GAPS = "gaps"
    PROPOSAL = "proposal"

class RunStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class DemandSignal(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class RawPost(BaseModel):
    id: Optional[int] = None
    source: Source
    external_id: str
    data: dict[str, Any]
    scraped_at: datetime = Field(default_factory=datetime.utcnow)

class NormalizedContent(BaseModel):
    id: Optional[int] = None
    raw_post_id: int
    content_type: ContentType
    title: Optional[str] = None
    body: Optional[str] = None
    engagement_score: int = Field(ge=0, le=100)
    source: Source
    external_url: Optional[str] = None
    created_at: Optional[datetime] = None
    processed_at: datetime = Field(default_factory=datetime.utcnow)

class AnalysisCache(BaseModel):
    id: Optional[int] = None
    stage: AnalysisStage
    input_hash: str = Field(min_length=64, max_length=64)
    output: dict[str, Any]
    model_used: Optional[str] = None
    tokens_used: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class AnalysisRun(BaseModel):
    id: Optional[int] = None
    run_id: str
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    sources_used: list[Source] = []
    final_output_path: Optional[str] = None
    status: RunStatus = RunStatus.IN_PROGRESS
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

class MarketGap(BaseModel):
    gap_id: str
    description: str
    demand_signal: DemandSignal
    competitive_landscape: str
    evidence: dict[str, list[str]]

class ProductProposal(BaseModel):
    proposal_id: str
    gap_id: str
    problem_statement: str
    solution_approach: str
    evidence_refs: list[str]
    template_content: str
```
