# CLI Interface Contract: Product Idea Discovery Tool

**Date**: 2026-01-16
**Feature**: 001-product-idea-discovery

## Overview

This document defines the command-line interface contract for the Product Idea Discovery Tool. Since this is a CLI application (not a web API), contracts are defined as command specifications with inputs, outputs, and exit codes.

---

## Global Options

All commands support these global options:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--config` | PATH | `~/.product-ideas/config.yaml` | Path to configuration file |
| `--json` | FLAG | false | Output in JSON format instead of human-readable |
| `--verbose` / `-v` | FLAG | false | Enable verbose logging |
| `--quiet` / `-q` | FLAG | false | Suppress non-error output |
| `--help` | FLAG | - | Show help message |

---

## Commands

### 1. `product-ideas run`

**Purpose**: Execute full pipeline (scrape → analyze → generate)

**Usage**:
```bash
product-ideas run [OPTIONS]
```

**Options**:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--sources` | TEXT | `all` | Comma-separated list: `all`, `ph`, `reddit`, `twitter`, `hn` |
| `--days` | INT | `90` | Number of days to look back |
| `--template` | PATH | `templates/proposal.md` | Path to proposal template |
| `--output` | PATH | `output/report-{timestamp}.md` | Output file path |
| `--top-n` | INT | `3` | Number of top gaps to generate proposals for |
| `--skip-scrape` | FLAG | false | Use existing scraped data only |
| `--no-cache` | FLAG | false | Ignore analysis cache |

**Output (human-readable)**:
```
Product Idea Discovery Tool v1.0.0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[1/4] Scraping sources...
  ✓ ProductHunt: 127 items
  ✓ Reddit: 243 items
  ✓ Twitter: 89 items
  ✓ HackerNews: 156 items

[2/4] Analyzing data...
  ✓ Summarization complete
  ✓ Cross-reference complete
  ✓ Validation complete

[3/4] Identifying market gaps...
  ✓ Found 5 gaps (3 high-confidence)

[4/4] Generating proposals...
  ✓ Generated 3 proposals

Report saved to: output/report-2026-01-16.md
```

**Output (JSON)**:
```json
{
  "status": "success",
  "run_id": "uuid",
  "scrape_summary": {
    "producthunt": 127,
    "reddit": 243,
    "twitter": 89,
    "hackernews": 156
  },
  "gaps_found": 5,
  "proposals_generated": 3,
  "output_path": "output/report-2026-01-16.md",
  "duration_seconds": 1247
}
```

**Exit Codes**:
| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Configuration error (missing API key, invalid config) |
| 3 | Scrape error (fewer than 2 sources succeeded) |
| 4 | Analysis error (AI API failure) |

---

### 2. `product-ideas scrape`

**Purpose**: Scrape data from sources without analysis

**Usage**:
```bash
product-ideas scrape [OPTIONS]
```

**Options**:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--sources` | TEXT | `all` | Comma-separated list: `all`, `ph`, `reddit`, `twitter`, `hn` |
| `--days` | INT | `90` | Number of days to look back |
| `--force` | FLAG | false | Re-scrape even if data exists |

**Output (human-readable)**:
```
Scraping sources (last 90 days)...

ProductHunt:
  ✓ 127 products scraped (23 new, 104 cached)

Reddit:
  ✓ 243 posts scraped (67 new, 176 cached)

Twitter:
  ✗ Failed: Rate limit exceeded (will retry next run)

HackerNews:
  ✓ 156 stories scraped (41 new, 115 cached)

Summary: 3/4 sources succeeded, 526 total items
```

**Output (JSON)**:
```json
{
  "status": "partial_success",
  "sources": {
    "producthunt": {"status": "success", "total": 127, "new": 23},
    "reddit": {"status": "success", "total": 243, "new": 67},
    "twitter": {"status": "failed", "error": "Rate limit exceeded"},
    "hackernews": {"status": "success", "total": 156, "new": 41}
  },
  "total_items": 526,
  "successful_sources": 3
}
```

**Exit Codes**:
| Code | Meaning |
|------|---------|
| 0 | All sources succeeded |
| 1 | General error |
| 2 | Configuration error |
| 3 | Partial success (some sources failed but ≥2 succeeded) |
| 4 | Insufficient sources (<2 succeeded) |

---

### 3. `product-ideas analyze`

**Purpose**: Run AI analysis on scraped data

**Usage**:
```bash
product-ideas analyze [OPTIONS]
```

**Options**:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--use-cache` | FLAG | true | Use cached analysis when available |
| `--validate` | FLAG | false | Run extra validation pass on findings |
| `--stages` | TEXT | `all` | Comma-separated: `summarize`, `cross_reference`, `validate`, `gaps` |

**Output (human-readable)**:
```
Analyzing scraped data...

Stage 1: Summarization
  ✓ ProductHunt: 12 themes, 8 pain points
  ✓ Reddit: 18 themes, 15 pain points
  ✓ HackerNews: 9 themes, 6 pain points
  (cached) Twitter: using previous analysis

Stage 2: Cross-Reference
  ✓ Found 23 common patterns across sources

Stage 3: Validation
  ✓ 19 findings validated (4 low-confidence flagged)

Stage 4: Gap Analysis
  ✓ Identified 5 market gaps
    - High confidence: 3
    - Medium confidence: 2

Analysis complete. Run 'product-ideas generate' to create proposals.
```

**Output (JSON)**:
```json
{
  "status": "success",
  "stages": {
    "summarize": {"status": "success", "themes": 39, "pain_points": 29, "cached": 1},
    "cross_reference": {"status": "success", "patterns": 23},
    "validate": {"status": "success", "validated": 19, "flagged": 4},
    "gaps": {"status": "success", "total": 5, "high_confidence": 3, "medium_confidence": 2}
  },
  "tokens_used": 45230,
  "cache_hits": 1
}
```

**Exit Codes**:
| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | No scraped data available |
| 4 | AI API failure |

---

### 4. `product-ideas generate`

**Purpose**: Generate product proposals from analysis

**Usage**:
```bash
product-ideas generate [OPTIONS]
```

**Options**:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--template` | PATH | `templates/proposal.md` | Path to proposal template |
| `--output` | PATH | `output/report-{timestamp}.md` | Output file path |
| `--top-n` | INT | `3` | Number of top gaps to generate proposals for |
| `--gap-id` | TEXT | - | Generate proposal for specific gap ID |

**Output (human-readable)**:
```
Generating proposals...

Using template: templates/proposal.md

Gap 1: "Unified Productivity Dashboard"
  ✓ Proposal generated (high confidence)

Gap 2: "Privacy-First Analytics Alternative"
  ✓ Proposal generated (high confidence)

Gap 3: "Cross-Platform Bookmark Manager"
  ✓ Proposal generated (medium confidence)

Report saved to: output/report-2026-01-16.md
```

**Output (JSON)**:
```json
{
  "status": "success",
  "proposals": [
    {"gap_id": "gap-001", "title": "Unified Productivity Dashboard", "confidence": "high"},
    {"gap_id": "gap-002", "title": "Privacy-First Analytics Alternative", "confidence": "high"},
    {"gap_id": "gap-003", "title": "Cross-Platform Bookmark Manager", "confidence": "medium"}
  ],
  "output_path": "output/report-2026-01-16.md",
  "tokens_used": 12450
}
```

**Exit Codes**:
| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | No analysis data available |
| 3 | Template parsing error |
| 4 | AI API failure |

---

### 5. `product-ideas status`

**Purpose**: Show current state of database and cache

**Usage**:
```bash
product-ideas status
```

**Output (human-readable)**:
```
Product Idea Discovery Tool - Status
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Database: ~/.product-ideas/data.db (4.2 MB)

Scraped Data:
  ProductHunt: 127 items (last: 2026-01-16)
  Reddit:      243 items (last: 2026-01-16)
  Twitter:      89 items (last: 2026-01-15)
  HackerNews:  156 items (last: 2026-01-16)

Analysis Cache:
  Cached stages: 4/5
  Cache size: 1.8 MB
  Last analysis: 2026-01-16 14:32:00

Recent Runs:
  run-abc123 | 2026-01-16 | completed | output/report-2026-01-16.md
  run-def456 | 2026-01-15 | completed | output/report-2026-01-15.md
```

**Output (JSON)**:
```json
{
  "database": {
    "path": "~/.product-ideas/data.db",
    "size_bytes": 4404019
  },
  "scraped_data": {
    "producthunt": {"count": 127, "last_scrape": "2026-01-16T10:30:00Z"},
    "reddit": {"count": 243, "last_scrape": "2026-01-16T10:32:00Z"},
    "twitter": {"count": 89, "last_scrape": "2026-01-15T18:45:00Z"},
    "hackernews": {"count": 156, "last_scrape": "2026-01-16T10:35:00Z"}
  },
  "cache": {
    "stages_cached": 4,
    "size_bytes": 1887436,
    "last_analysis": "2026-01-16T14:32:00Z"
  },
  "recent_runs": [
    {"run_id": "run-abc123", "date": "2026-01-16", "status": "completed", "output": "output/report-2026-01-16.md"}
  ]
}
```

**Exit Codes**:
| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Database not found |

---

### 6. `product-ideas cache`

**Purpose**: Manage analysis cache

**Usage**:
```bash
product-ideas cache <SUBCOMMAND>
```

**Subcommands**:

#### `product-ideas cache clear`

Clears all cached analysis data.

```bash
product-ideas cache clear [--stage STAGE]
```

| Option | Type | Description |
|--------|------|-------------|
| `--stage` | TEXT | Clear specific stage only: `summarize`, `cross_reference`, `validate`, `gaps`, `proposal` |

**Output**:
```
Cache cleared successfully.
  Removed: 5 cached entries
  Freed: 1.8 MB
```

#### `product-ideas cache stats`

Shows cache statistics.

**Output**:
```
Cache Statistics:
  summarize:       4 entries, 0.8 MB
  cross_reference: 1 entry,  0.4 MB
  validate:        1 entry,  0.3 MB
  gaps:            1 entry,  0.2 MB
  proposal:        3 entries, 0.1 MB
  ─────────────────────────────────
  Total:          10 entries, 1.8 MB
```

---

### 7. `product-ideas export`

**Purpose**: Export scraped data to file

**Usage**:
```bash
product-ideas export [OPTIONS]
```

**Options**:

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--format` | TEXT | `json` | Output format: `json`, `csv` |
| `--output` | PATH | `export-{timestamp}.{format}` | Output file path |
| `--sources` | TEXT | `all` | Filter by sources |
| `--type` | TEXT | `all` | Filter by content type |

**Output**:
```
Exporting data...
  Format: JSON
  Sources: all
  Records: 615

Exported to: export-2026-01-16.json
```

---

## Configuration File Schema

**Location**: `~/.product-ideas/config.yaml` or `./config.yaml`

```yaml
# Scraping settings
scraping:
  days_back: 90
  rate_limit_seconds: 2
  max_items_per_source: 500

  reddit:
    subreddits:
      - SideProject
      - startups
      - Entrepreneur
      - AppIdeas
      - productivity

  twitter:
    nitter_instances:
      - xcancel.com
      - nitter.poast.org

  producthunt:
    categories:
      - productivity
      - developer-tools
      - design-tools
      - lifestyle

  hackernews:
    min_points: 5

# Analysis settings
analysis:
  model: claude-sonnet-4-20250514
  batch_size: 30
  validation_passes: 1

# Output settings
output:
  directory: ./output
  template_path: ./templates/proposal.md

# Database settings
database:
  path: ~/.product-ideas/data.db
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Anthropic API key for Claude |
| `TWITTER_USERNAME` | No | X/Twitter account username (for twscrape) |
| `TWITTER_PASSWORD` | No | X/Twitter account password (for twscrape) |
| `PRODUCT_IDEAS_CONFIG` | No | Override default config path |
| `PRODUCT_IDEAS_DB` | No | Override default database path |

---

## Error Messages

| Error | Cause | Resolution |
|-------|-------|------------|
| `ANTHROPIC_API_KEY not set` | Missing environment variable | Set `export ANTHROPIC_API_KEY=sk-...` |
| `Insufficient sources: 1/2 required` | Only one source succeeded | Check network/credentials; run with `--sources` to specify available sources |
| `No scraped data found` | Database empty | Run `product-ideas scrape` first |
| `Template not found: {path}` | Invalid template path | Check `--template` path exists |
| `Rate limit exceeded for {source}` | Too many requests | Wait and retry; check rate limit settings |
| `AI API error: {message}` | Claude API failure | Check API key; retry with `--no-cache` |
