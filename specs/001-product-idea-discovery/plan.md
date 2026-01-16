# Implementation Plan: Product Idea Discovery Tool

**Branch**: `001-product-idea-discovery` | **Date**: 2026-01-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-product-idea-discovery/spec.md`

## Summary

A CLI tool that aggregates data from ProductHunt, Reddit, Twitter/X, and HackerNews to identify market gaps in consumer utility applications. The tool scrapes content from these platforms, stores it locally in SQLite, runs a 5-stage AI analysis pipeline (summarize → cross-reference → validate → gap analysis → proposal generation), and outputs markdown reports with actionable product proposals.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: Typer (CLI), Rich (terminal UI), Requests/BeautifulSoup/Playwright (scraping), Anthropic SDK (AI), Pydantic (validation), SQLite-utils (database), PyYAML (config), Tenacity (retry logic)
**Storage**: SQLite (local file, ~1GB for 90-day data)
**Testing**: pytest, pytest-asyncio
**Target Platform**: macOS, Linux (CLI)
**Project Type**: Single project (CLI tool)
**Performance Goals**: Full pipeline completes within 30 minutes for 90-day, 4-source run; 100+ items scraped per source
**Constraints**: Minimum 2 sources required for analysis; API credentials via environment variables only
**Scale/Scope**: Single user, local execution, ~500 items per source max

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Simplicity (YAGNI) - ✅ PASS

| Check | Status | Notes |
|-------|--------|-------|
| No speculative features | ✅ | All features map directly to spec requirements |
| No premature abstractions | ✅ | Single project structure, no unnecessary layers |
| Minimal dependencies | ✅ | Each dependency serves a specific, immediate need |
| Simplest solution | ✅ | SQLite over complex DB, CLI over web UI |

### II. Documentation-Driven - ✅ PASS

| Check | Status | Notes |
|-------|--------|-------|
| Spec exists before implementation | ✅ | spec.md completed with clarifications |
| User stories with acceptance criteria | ✅ | 5 user stories with Given/When/Then scenarios |
| Docs updated with behavior changes | N/A | Initial implementation |

### III. Rapid Prototyping - ✅ PASS

| Check | Status | Notes |
|-------|--------|-------|
| Working increments frequently | ✅ | User stories prioritized for incremental delivery (P1→P5) |
| Learning over polish | ✅ | MVP focuses on P1 (full pipeline) first |
| Willing to throw away | ✅ | Scrapers designed as independent modules |

**Gate Status**: PASSED - Proceeding to Phase 0

## Project Structure

### Documentation (this feature)

```text
specs/001-product-idea-discovery/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (internal CLI contracts)
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/
├── __init__.py
├── cli.py                    # Typer CLI interface
├── config.py                 # Configuration loading (YAML + env vars)
├── scrapers/
│   ├── __init__.py
│   ├── base.py               # Abstract base scraper
│   ├── producthunt.py
│   ├── reddit.py
│   ├── twitter.py
│   └── hackernews.py
├── storage/
│   ├── __init__.py
│   ├── database.py           # SQLite operations
│   └── models.py             # Pydantic models
├── analysis/
│   ├── __init__.py
│   ├── pipeline.py           # Main analysis orchestrator
│   ├── summarizer.py         # Stage 1: Source summarization
│   ├── cross_reference.py    # Stage 2: Cross-referencing
│   ├── validator.py          # Stage 3: Validation
│   ├── gap_analyzer.py       # Stage 4: Gap analysis
│   └── proposal_generator.py # Stage 5: Proposal generation
├── ai/
│   ├── __init__.py
│   ├── client.py             # Anthropic client wrapper
│   └── prompts.py            # Prompt templates
└── output/
    ├── __init__.py
    └── renderer.py           # Markdown output generation

tests/
├── __init__.py
├── unit/
│   ├── test_scrapers.py
│   ├── test_storage.py
│   └── test_analysis.py
├── integration/
│   └── test_pipeline.py
└── fixtures/
    └── sample_data.json

templates/
└── proposal.md               # Default proposal template

output/                       # Generated reports (gitignored)
```

**Structure Decision**: Single project structure selected. This is a CLI tool with no frontend/backend separation needed. All components are part of one Python package.

## Complexity Tracking

> No violations to justify - design follows Simplicity principle throughout.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| N/A | N/A | N/A |
