# Tasks: Product Idea Discovery Tool

**Feature**: 001-product-idea-discovery
**Generated**: 2026-01-16
**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

## Task Legend

- `[ ]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[!]` - Blocked
- `||` - Can be parallelized with adjacent `||` tasks
- `P1-P5` - Priority (P1 = highest)
- `US1-US5` - User Story reference

---

## Phase 1: Project Setup

> Foundation tasks that all other phases depend on.

- [x] [T001] Setup Python project structure with pyproject.toml
  - Create `pyproject.toml` with dependencies: typer, rich, requests, beautifulsoup4, playwright, anthropic, pydantic, sqlite-utils, pyyaml, tenacity
  - Create `src/__init__.py`
  - Configure pytest in pyproject.toml
  - **File**: `pyproject.toml`

- [x] [T002] || Create Pydantic models for all entities
  - Implement Source, ContentType, AnalysisStage, RunStatus, DemandSignal enums
  - Implement RawPost, NormalizedContent, AnalysisCache, AnalysisRun models
  - Implement MarketGap, ProductProposal models (in-memory)
  - **File**: `src/storage/models.py`
  - **Ref**: data-model.md lines 398-482

- [x] [T003] || Create SQLite database module
  - Implement Database class with connection management
  - Create `init_db()` to run schema creation
  - Implement upsert methods for RawPost (dedup by source+external_id)
  - Implement CRUD for NormalizedContent, AnalysisCache, AnalysisRun
  - **File**: `src/storage/database.py`
  - **Ref**: data-model.md SQL schema lines 325-386

- [x] [T004] Create configuration module
  - Implement ScrapingConfig, AnalysisConfig, OutputConfig, DatabaseConfig Pydantic models
  - Load from `~/.product-ideas/config.yaml` or `./config.yaml`
  - Load ANTHROPIC_API_KEY, TWITTER_USERNAME, TWITTER_PASSWORD from env
  - Validate required env vars present (fail fast with clear error)
  - **File**: `src/config.py`
  - **Ref**: cli-interface.md lines 434-482, FR-018, FR-026

- [x] [T005] Create base CLI structure with Typer
  - Initialize Typer app with global options (--config, --json, --verbose, --quiet)
  - Implement version command
  - Set up Rich console for styled output
  - **File**: `src/cli.py`
  - **Ref**: cli-interface.md lines 14-23

---

## Phase 2: Scraper Foundation

> Abstract base and shared utilities for all scrapers.

- [x] [T006] Create abstract base scraper class
  - Define abstract methods: `scrape()`, `normalize()`, `get_source_name()`
  - Implement rate limiting with configurable delays (Tenacity)
  - Implement retry with exponential backoff + jitter (FR-021)
  - Implement deduplication check against database (FR-007)
  - **File**: `src/scrapers/base.py`
  - **Depends**: T002, T003, T004

- [x] [T007] Create scraper factory and registry
  - Implement `get_scraper(source_name)` factory function
  - Register all scrapers by name: ph, reddit, twitter, hn
  - **File**: `src/scrapers/__init__.py`
  - **Depends**: T006

---

## Phase 3: User Story 1 - Full Discovery Pipeline (P1)

> Core end-to-end flow: scrape → analyze → generate.

### 3.1 Scrapers

- [x] [T008] [P1] [US1,US2] || Implement ProductHunt scraper
  - Use GraphQL API as primary (`https://api.producthunt.com/v2/`)
  - Implement Playwright fallback for web scraping
  - Handle pagination via GraphQL cursor (FR-006)
  - Extract: product_id, name, tagline, description, url, launch_date, upvotes, comments, categories
  - Rate limit: 2-3 second delays
  - **File**: `src/scrapers/producthunt.py`
  - **Depends**: T006
  - **Ref**: research.md lines 12-35, FR-001, FR-006

- [x] [T009] [P1] [US1,US2] || Implement Reddit scraper
  - Use JSON endpoint: `https://old.reddit.com/r/{subreddit}/top.json?t=month`
  - Custom User-Agent: `product-ideas-cli/1.0`
  - Handle pagination via `after` parameter (FR-006)
  - Extract: post_id, subreddit, title, body, url, score, num_comments, comments, flair, created_at
  - Rate limit: 2 second delays
  - **File**: `src/scrapers/reddit.py`
  - **Depends**: T006
  - **Ref**: research.md lines 40-61, FR-002, FR-006

- [x] [T010] [P1] [US1,US2] || Implement Twitter/X scraper
  - Use twscrape as primary method
  - Implement Nitter fallback (xcancel.com, nitter.poast.org)
  - Handle pagination via twscrape cursor API (FR-006)
  - Extract: tweet_id, author_handle, author_name, text, url, likes, retweets, replies_count, replies, hashtags, created_at
  - Rate limit: 3-5 second variable delays
  - **File**: `src/scrapers/twitter.py`
  - **Depends**: T006
  - **Ref**: research.md lines 63-89, FR-003, FR-006

- [x] [T011] [P1] [US1,US2] || Implement HackerNews scraper
  - Use Algolia API: `https://hn.algolia.com/api/v1/search_by_date`
  - Query params: tags=show_hn,ask_hn, numericFilters=points>5
  - Handle pagination via `page` and `hitsPerPage` parameters (FR-006)
  - Extract: story_id, type, title, url, text, author, points, num_comments, comments, created_at
  - Rate limit: 2 second delays
  - **File**: `src/scrapers/hackernews.py`
  - **Depends**: T006
  - **Ref**: research.md lines 93-115, FR-004, FR-006

### 3.2 AI Analysis Pipeline

- [x] [T012] [P1] [US1] Create Anthropic client wrapper
  - Initialize with ANTHROPIC_API_KEY
  - Implement `call_claude()` with model selection (claude-sonnet-4-20250514)
  - Implement token tracking
  - Implement caching lookup/store via AnalysisCache
  - Validate AI response structure; retry with clarified prompt on invalid output (FR-023)
  - **File**: `src/ai/client.py`
  - **Depends**: T003, T004
  - **Ref**: research.md lines 118-135, FR-023

- [x] [T013] [P1] [US1] Create prompt templates
  - SUMMARIZE_PROMPT: Extract themes, pain points, feature requests from source data
  - CROSS_REFERENCE_PROMPT: Find common patterns across sources
  - VALIDATE_PROMPT: Verify findings against evidence, assign confidence
  - GAP_ANALYSIS_PROMPT: Identify unmet needs and product shortcomings
  - PROPOSAL_PROMPT: Generate product proposal from gap
  - **File**: `src/ai/prompts.py`

- [x] [T014] [P1] [US1,US3] Implement Stage 1: Source Summarizer
  - Batch normalized content (30 items per call)
  - Call Claude with SUMMARIZE_PROMPT per source
  - Extract themes, pain_points, feature_requests
  - Cache results keyed by stage+input_hash
  - **File**: `src/analysis/summarizer.py`
  - **Depends**: T012, T013
  - **Ref**: FR-012

- [x] [T015] [P1] [US1,US3] Implement Stage 2: Cross-Referencer
  - Take summaries from all sources
  - Call Claude with CROSS_REFERENCE_PROMPT
  - Extract common_patterns list
  - Cache results
  - **File**: `src/analysis/cross_reference.py`
  - **Depends**: T012, T013
  - **Ref**: FR-013

- [x] [T016] [P1] [US1,US3] Implement Stage 3: Validator
  - Take cross-referenced patterns
  - Call Claude with VALIDATE_PROMPT + original evidence
  - Assign confidence scores (high/medium/low)
  - Flag low-confidence claims
  - Cache results
  - **File**: `src/analysis/validator.py`
  - **Depends**: T012, T013
  - **Ref**: FR-014

- [x] [T017] [P1] [US1,US3] Implement Stage 4: Gap Analyzer
  - Take validated patterns
  - Call Claude with GAP_ANALYSIS_PROMPT
  - Generate MarketGap objects with demand_signal and evidence
  - Cache results
  - **File**: `src/analysis/gap_analyzer.py`
  - **Depends**: T012, T013
  - **Ref**: FR-015

- [x] [T018] [P1] [US1,US4] Implement Stage 5: Proposal Generator
  - Take MarketGap objects
  - Load template from --template path or default
  - Call Claude with PROPOSAL_PROMPT per gap
  - Generate ProductProposal objects
  - Cache results
  - **File**: `src/analysis/proposal_generator.py`
  - **Depends**: T012, T013
  - **Ref**: FR-016

- [x] [T019] [P1] [US1] Create analysis pipeline orchestrator
  - Coordinate stages 1-5 in sequence
  - Track progress via Rich Progress
  - Enforce minimum 2 sources rule (FR-025)
  - Handle stage failures gracefully
  - Return AnalysisRun with status
  - **File**: `src/analysis/pipeline.py`
  - **Depends**: T014, T015, T016, T017, T018

### 3.3 Output Generation

- [ ] [T020] [P1] [US1] Create markdown report renderer
  - Render Executive Summary section
  - Render Market Landscape section (sources, stats)
  - Render Identified Market Gaps section with evidence
  - Render Product Proposals section
  - Save to output directory with timestamp
  - **File**: `src/output/renderer.py`
  - **Depends**: T002

- [ ] [T021] [P1] [US1] Create default proposal template
  - Include placeholders: {{problem}}, {{solution}}, {{evidence}}, {{competitive_landscape}}
  - **File**: `templates/proposal.md`

### 3.4 CLI Commands - Full Pipeline

- [ ] [T022] [P1] [US1] Implement `product-ideas run` command
  - Options: --sources, --days, --template, --output, --top-n, --skip-scrape, --no-cache
  - Execute: scrape → analyze → generate pipeline
  - Display Rich progress bars for each stage
  - Output JSON if --json flag set
  - Exit codes: 0 success, 2 config error, 3 scrape error, 4 analysis error
  - **File**: `src/cli.py` (add run command)
  - **Depends**: T007, T019, T020
  - **Ref**: cli-interface.md lines 28-100

---

## Phase 4: User Story 2 - Scrape Data Sources (P2)

> Standalone scraping capability.

- [ ] [T023] [P2] [US2] Implement `product-ideas scrape` command
  - Options: --sources, --days, --force
  - Execute all selected scrapers
  - Store results in database
  - Display per-source success/failure with counts
  - Support partial success (some sources fail but ≥2 succeed)
  - Exit codes: 0 all success, 3 partial success, 4 insufficient sources
  - **File**: `src/cli.py` (add scrape command)
  - **Depends**: T007, T008, T009, T010, T011
  - **Ref**: cli-interface.md lines 103-162

- [ ] [T024] [P2] [US2] Implement content normalization
  - Calculate engagement_score per source formula
  - Classify content_type (product_launch, user_request, complaint, feature_request, discussion)
  - Store NormalizedContent linked to RawPost
  - **File**: `src/storage/database.py` (add normalize method)
  - **Depends**: T002, T003
  - **Ref**: data-model.md lines 174-201

---

## Phase 5: User Story 3 - Analyze Collected Data (P3)

> Standalone analysis capability.

- [ ] [T025] [P3] [US3] Implement `product-ideas analyze` command
  - Options: --use-cache, --validate, --stages
  - Check database has scraped data (exit 2 if empty)
  - Run selected stages or all stages
  - Display Rich progress for each stage
  - Output JSON if --json flag set
  - Exit codes: 0 success, 2 no data, 4 AI error
  - **File**: `src/cli.py` (add analyze command)
  - **Depends**: T019
  - **Ref**: cli-interface.md lines 165-228

---

## Phase 6: User Story 4 - Generate Product Proposals (P4)

> Standalone proposal generation.

- [ ] [T026] [P4] [US4] Implement template validation
  - Parse template file
  - Check required placeholders exist
  - Report specific parsing errors
  - **File**: `src/output/renderer.py` (add validate_template)
  - **Depends**: T020

- [ ] [T027] [P4] [US4] Implement `product-ideas generate` command
  - Options: --template, --output, --top-n, --gap-id
  - Check analysis data exists (exit 2 if empty)
  - Validate template (exit 3 on parse error)
  - Generate proposals for top N gaps or specific gap
  - Save report to output path
  - Exit codes: 0 success, 2 no data, 3 template error, 4 AI error
  - **File**: `src/cli.py` (add generate command)
  - **Depends**: T018, T026
  - **Ref**: cli-interface.md lines 231-289

---

## Phase 7: User Story 5 - Manage Cache and Export (P5)

> Utility commands for power users.

- [ ] [T028] [P5] [US5] || Implement `product-ideas status` command
  - Show database path and size
  - Show scraped data counts per source with last scrape date
  - Show cache statistics (stages cached, size, last analysis)
  - Show recent runs list
  - Support --json output
  - Exit codes: 0 success, 1 database not found
  - **File**: `src/cli.py` (add status command)
  - **Depends**: T003
  - **Ref**: cli-interface.md lines 292-353

- [ ] [T029] [P5] [US5] || Implement `product-ideas cache clear` command
  - Options: --stage (optional, clear specific stage only)
  - Delete cache entries from analysis_cache table
  - Report entries removed and space freed
  - **File**: `src/cli.py` (add cache subcommand)
  - **Depends**: T003
  - **Ref**: cli-interface.md lines 356-401

- [ ] [T030] [P5] [US5] || Implement `product-ideas cache stats` command
  - Show entry counts and sizes per stage
  - Show total cache size
  - **File**: `src/cli.py` (add cache stats subcommand)
  - **Depends**: T003
  - **Ref**: cli-interface.md lines 386-401

- [ ] [T031] [P5] [US5] || Implement `product-ideas export` command
  - Options: --format (json, csv), --output, --sources, --type
  - Query database with filters
  - Export to specified format
  - Report record count
  - **File**: `src/cli.py` (add export command)
  - **Depends**: T003
  - **Ref**: cli-interface.md lines 404-431

---

## Phase 8: Testing

> Unit and integration tests.

- [ ] [T032] || Create test fixtures
  - Sample RawPost data for each source (ProductHunt, Reddit, Twitter, HackerNews)
  - Sample NormalizedContent data
  - Sample AI responses for each stage
  - **File**: `tests/fixtures/sample_data.json`

- [ ] [T033] || Write unit tests for scrapers
  - Test each scraper's normalize() method
  - Test rate limiting behavior
  - Test deduplication logic
  - Mock HTTP responses
  - **File**: `tests/unit/test_scrapers.py`
  - **Depends**: T008, T009, T010, T011, T032

- [ ] [T034] || Write unit tests for storage
  - Test RawPost upsert (deduplication)
  - Test NormalizedContent CRUD
  - Test AnalysisCache lookup/store
  - Test AnalysisRun state transitions
  - **File**: `tests/unit/test_storage.py`
  - **Depends**: T003, T032

- [ ] [T035] || Write unit tests for analysis pipeline
  - Test each stage with mocked AI responses
  - Test cache hit/miss behavior
  - Test minimum sources validation
  - **File**: `tests/unit/test_analysis.py`
  - **Depends**: T019, T032

- [ ] [T036] Write integration test for full pipeline
  - Test `product-ideas run` end-to-end with mocked scrapers and AI
  - Verify report output structure
  - Verify exit codes
  - **File**: `tests/integration/test_pipeline.py`
  - **Depends**: T022, T032

---

## Phase 9: Documentation & Polish

> Final documentation and cleanup.

- [ ] [T037] Create README.md
  - Project overview
  - Installation instructions
  - Quick start guide
  - Configuration reference
  - CLI command reference
  - **File**: `README.md`
  - **Depends**: T022

- [ ] [T038] Add .gitignore entries
  - Ignore output/, *.db, .env, __pycache__, .pytest_cache
  - **File**: `.gitignore`

- [ ] [T039] Final constitution compliance check
  - Verify Simplicity: No speculative features added
  - Verify Documentation-Driven: All features documented in spec
  - Verify Rapid Prototyping: Incremental delivery possible
  - Update plan.md complexity tracking if violations found
  - **File**: `specs/001-product-idea-discovery/plan.md`
  - **Depends**: T037

---

## Dependency Graph

```
Phase 1: Setup
T001 ─┬─► T002 ─┬─► T006 ─► T007 ─┬─► T008 ─┐
      │        │                  ├─► T009 ─┤
      │        │                  ├─► T010 ─┤
      │        │                  └─► T011 ─┴─► T023 (US2)
      │        │
      ├─► T003 ─┼─► T012 ─► T013 ─┬─► T014 ─┐
      │        │                  ├─► T015 ─┤
      │        │                  ├─► T016 ─┤
      │        │                  ├─► T017 ─┤
      │        │                  └─► T018 ─┴─► T019 ─► T022 (US1)
      │        │                                        │
      │        │                                        ├─► T025 (US3)
      │        │                                        └─► T027 (US4)
      │        │
      ├─► T004 ─┘
      │
      └─► T005

Phase 2: Scraper Foundation
T006 ─► T007

Phase 3-7: User Stories (US1-US5)
[See inline dependencies above]

Phase 8: Testing
T032 ─┬─► T033
      ├─► T034
      ├─► T035
      └─► T036

Phase 9: Polish
T022 ─► T037 ─► T039
```

---

## Summary

| Phase | Tasks | Priority | User Stories |
|-------|-------|----------|--------------|
| 1. Setup | T001-T005 | - | - |
| 2. Scraper Foundation | T006-T007 | - | - |
| 3. Full Pipeline | T008-T022 | P1 | US1, US2, US3, US4 |
| 4. Scrape Sources | T023-T024 | P2 | US2 |
| 5. Analyze Data | T025 | P3 | US3 |
| 6. Generate Proposals | T026-T027 | P4 | US4 |
| 7. Cache & Export | T028-T031 | P5 | US5 |
| 8. Testing | T032-T036 | - | - |
| 9. Polish | T037-T039 | - | - |

**Total Tasks**: 39
**Critical Path**: T001 → T002 → T006 → T008-T011 → T019 → T022
