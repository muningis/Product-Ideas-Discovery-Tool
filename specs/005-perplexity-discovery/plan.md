# Implementation Plan: Perplexity Integration in Discovery Phase

**Branch**: `005-perplexity-discovery` | **Date**: 2026-01-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-perplexity-discovery/spec.md`

## Summary

Integrate Perplexity web search as an additional data source in the discovery/scraping phase. The existing `PerplexityClient` (used only in refinement) will be extended with a scraper adapter that conforms to the existing scraper architecture. Perplexity will auto-include in `--sources all` when API key is set.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: Typer, Rich, Pydantic, SQLite-utils, Tenacity, Perplexity API (existing)
**Storage**: SQLite (`~/.product-ideas/data.db`)
**Testing**: pytest
**Target Platform**: macOS/Linux CLI
**Project Type**: Single project CLI tool
**Performance Goals**: 60 seconds for 5 queries (per SC-001)
**Constraints**: Perplexity API rate limits, cost per query
**Scale/Scope**: Single user CLI, ~5-10 queries per run

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Simplicity (YAGNI) | PASS | Reuses existing PerplexityClient and scraper architecture. No new abstractions—just adapter pattern to integrate existing code. |
| II. Documentation-Driven | PASS | Spec created and clarified before implementation. |
| III. Rapid Prototyping | PASS | Single feature, incremental delivery, reuses 90% of existing infrastructure. |

## Project Structure

### Documentation (this feature)

```text
specs/005-perplexity-discovery/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (N/A - CLI only)
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── scrapers/
│   ├── __init__.py          # UPDATE: Register perplexity scraper
│   ├── base.py              # Existing base scraper
│   ├── perplexity.py        # UPDATE: Add PerplexityScraper class
│   └── ...                  # Other scrapers unchanged
├── config.py                # UPDATE: Add PerplexityConfig, update ScrapingConfig
├── storage/
│   ├── models.py            # UPDATE: Add PERPLEXITY to Source enum
│   └── database.py          # UPDATE: Extend schema for perplexity source
├── cli.py                   # UPDATE: Auto-detect Perplexity in 'all', update status
└── ...

tests/
├── unit/
│   └── test_perplexity_scraper.py  # NEW
└── integration/
    └── test_perplexity_discovery.py # NEW
```

**Structure Decision**: Single project structure (existing). All changes are modifications to existing modules, following established patterns.

## Complexity Tracking

> No violations. Design reuses existing patterns without new abstractions.
