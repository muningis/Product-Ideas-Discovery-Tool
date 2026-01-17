# hackathon-idea-gen Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-01-16

## Active Technologies
- Python 3.11+ + Typer (CLI), Rich (terminal UI), Anthropic SDK, Pydantic (validation), SQLite-utils, PyYAML (002-custom-discovery-focus)
- SQLite (existing `~/.product-ideas/data.db`) (002-custom-discovery-focus)
- Python 3.11+ + Typer, Rich, Anthropic SDK, Pydantic, SQLite-utils, Tenacity, Requests (existing); Perplexity API client (new) (003-proposal-refinement)
- SQLite (`~/.product-ideas/data.db`) - existing (003-proposal-refinement)
- Python 3.11+ + Typer, Rich, Anthropic SDK, Pydantic, Tenacity, Perplexity API (existing) (004-enhanced-refinement-workflow)
- JSON files for pipeline state (`refined-{id}.state.json`), SQLite for caching (existing) (004-enhanced-refinement-workflow)
- Python 3.11+ + Typer, Rich, Pydantic, SQLite-utils, Tenacity, Perplexity API (existing) (005-perplexity-discovery)

- Python 3.11+ + Typer (CLI), Rich (terminal UI), Requests/BeautifulSoup/Playwright (scraping), Anthropic SDK (AI), Pydantic (validation), SQLite-utils (database), PyYAML (config), Tenacity (retry logic) (001-product-idea-discovery)

## Project Structure

```text
src/
tests/
```

## Commands

cd src [ONLY COMMANDS FOR ACTIVE TECHNOLOGIES][ONLY COMMANDS FOR ACTIVE TECHNOLOGIES] pytest [ONLY COMMANDS FOR ACTIVE TECHNOLOGIES][ONLY COMMANDS FOR ACTIVE TECHNOLOGIES] ruff check .

## Code Style

Python 3.11+: Follow standard conventions

## Recent Changes
- 005-perplexity-discovery: Added Python 3.11+ + Typer, Rich, Pydantic, SQLite-utils, Tenacity, Perplexity API (existing)
- 004-enhanced-refinement-workflow: Added Python 3.11+ + Typer, Rich, Anthropic SDK, Pydantic, Tenacity, Perplexity API (existing)
- 003-proposal-refinement: Added Python 3.11+ + Typer, Rich, Anthropic SDK, Pydantic, SQLite-utils, Tenacity, Requests (existing); Perplexity API client (new)


<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
