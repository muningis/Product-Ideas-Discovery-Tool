# Tasks: Perplexity Integration in Discovery Phase

**Input**: Design documents from `/specs/005-perplexity-discovery/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md

**Tests**: Not explicitly requested in spec. Test tasks omitted.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- All paths relative to repository root

---

## Phase 1: Setup

**Purpose**: Extend existing infrastructure for Perplexity source support

- [x] T001 Add PERPLEXITY value to Source enum in src/storage/models.py
- [x] T002 [P] Add QueryCategory enum (MARKET_TRENDS, PAIN_POINTS, COMPETITORS, SOLUTIONS, STATISTICS) in src/storage/models.py
- [x] T003 [P] Add PerplexityQuery model in src/storage/models.py
- [x] T004 [P] Add APIUsage model in src/storage/models.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema and configuration changes that all user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Update raw_posts CHECK constraint to include 'perplexity' source in src/storage/database.py SCHEMA
- [x] T006 Add api_usage table schema and indexes in src/storage/database.py SCHEMA
- [x] T007 Add Database.record_api_usage() method in src/storage/database.py
- [x] T008 Add Database.get_api_usage_summary() method in src/storage/database.py
- [x] T009 [P] Add PerplexityConfig model with queries_per_run, query_templates, enabled fields in src/config.py
- [x] T010 Add perplexity field to ScrapingConfig in src/config.py

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Enhanced Discovery with Web Search (Priority: P1) MVP

**Goal**: Integrate Perplexity as a valid scraping source that stores results in the database

**Independent Test**: Run `product-ideas scrape --sources perplexity` and verify results appear in database with source='perplexity'

### Implementation for User Story 1

- [x] T011 [US1] Create PerplexityScraper class extending BaseScraper in src/scrapers/perplexity.py with source property returning Source.PERPLEXITY
- [x] T012 [US1] Implement DEFAULT_QUERY_TEMPLATES list with 5 research angle templates in src/scrapers/perplexity.py
- [x] T013 [US1] Implement PerplexityScraper._generate_queries() to create PerplexityQuery list from templates and focus context in src/scrapers/perplexity.py
- [x] T014 [US1] Implement PerplexityScraper._do_request() wrapping existing PerplexityClient.search() in src/scrapers/perplexity.py
- [x] T015 [US1] Implement PerplexityScraper.scrape() to execute queries and return WebSearchResult as RawPost list in src/scrapers/perplexity.py
- [x] T016 [US1] Implement PerplexityScraper.normalize() to convert RawPost to NormalizedContent with content_type mapping in src/scrapers/perplexity.py
- [x] T017 [US1] Implement calculate_perplexity_engagement() for engagement score based on citations/facts/relevance in src/scrapers/perplexity.py
- [x] T018 [US1] Add 'perplexity' to name_map in parse_sources() in src/scrapers/__init__.py
- [x] T019 [US1] Update _register_all_scrapers() to conditionally register PerplexityScraper when PERPLEXITY_API_KEY is set in src/scrapers/__init__.py
- [x] T020 [US1] Add API key validation with clear error message when --sources perplexity is explicit but key missing in src/scrapers/perplexity.py
- [x] T021 [US1] Record API usage after each successful Perplexity query using Database.record_api_usage() in src/scrapers/perplexity.py

**Checkpoint**: User Story 1 complete - `product-ideas scrape --sources perplexity` works end-to-end

---

## Phase 4: User Story 2 - Focus-Aware Perplexity Queries (Priority: P2)

**Goal**: Queries incorporate focus context from --focus, --focus-preset, or config

**Independent Test**: Run `product-ideas scrape --sources perplexity --focus "remote work tools"` and verify generated queries contain "remote work tools"

### Implementation for User Story 2

- [x] T022 [US2] Update PerplexityScraper.__init__() to accept focus_context parameter in src/scrapers/perplexity.py
- [x] T023 [US2] Update PerplexityScraper._generate_queries() to interpolate {focus} placeholder with focus_context in src/scrapers/perplexity.py
- [x] T024 [US2] Update scrape command to resolve focus using resolve_focus() and pass to PerplexityScraper in src/cli.py
- [x] T025 [US2] Add date range context to queries when --days specified (append "in the last X days") in src/scrapers/perplexity.py
- [x] T026 [US2] Default to "dev-tools" preset focus_context when no focus specified in src/scrapers/perplexity.py

**Checkpoint**: User Story 2 complete - Focus context flows through to Perplexity queries

---

## Phase 5: User Story 3 - Configurable Query Generation (Priority: P3)

**Goal**: Users can control query count and templates via config

**Independent Test**: Set `scraping.perplexity.queries_per_run: 3` in config.yaml, run scrape, and verify exactly 3 queries executed

### Implementation for User Story 3

- [x] T027 [US3] Update PerplexityScraper to read queries_per_run from PerplexityConfig in src/scrapers/perplexity.py
- [x] T028 [US3] Update PerplexityScraper._generate_queries() to limit queries to queries_per_run count in src/scrapers/perplexity.py
- [x] T029 [US3] Update PerplexityScraper._generate_queries() to use custom query_templates from config when provided in src/scrapers/perplexity.py
- [x] T030 [US3] Add validation for custom templates (must contain {focus} placeholder) in src/config.py
- [x] T031 [US3] Update PerplexityScraper to check enabled flag and skip if disabled in src/scrapers/perplexity.py

**Checkpoint**: User Story 3 complete - Config fully controls Perplexity behavior

---

## Phase 6: Observability (Cross-Cutting)

**Purpose**: API usage visibility in status command (FR-011a, FR-011b)

- [x] T032 Add Perplexity query count display to status command output in src/cli.py
- [x] T033 Add Claude API usage (calls, tokens) display to status command output in src/cli.py
- [x] T034 Update analysis pipeline to call Database.record_api_usage() for Anthropic API calls in src/ai/client.py

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final validation and documentation

- [x] T035 Add logging for each Perplexity query attempt and result in src/scrapers/perplexity.py
- [x] T036 Validate quickstart.md scenarios work end-to-end
- [x] T037 Update example config.yaml with perplexity section and comments

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (Phase 1) completion - BLOCKS all user stories
- **User Stories (Phase 3-5)**: All depend on Foundational (Phase 2) completion
- **Observability (Phase 6)**: Depends on User Story 1 (Phase 3) completion
- **Polish (Phase 7)**: Depends on all user stories complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational - Extends US1's PerplexityScraper
- **User Story 3 (P3)**: Can start after Foundational - Extends US1's PerplexityScraper

Note: US2 and US3 both modify PerplexityScraper, so sequential implementation is recommended (P1 → P2 → P3)

### Within Each User Story

- Models/enums before scraper implementation
- Core scrape functionality before CLI integration
- Error handling integrated throughout

### Parallel Opportunities

**Phase 1 (Setup)**:
```bash
# Can run in parallel:
Task T002: "Add QueryCategory enum in src/storage/models.py"
Task T003: "Add PerplexityQuery model in src/storage/models.py"
Task T004: "Add APIUsage model in src/storage/models.py"
```

**Phase 2 (Foundational)**:
```bash
# T009 can run in parallel with database tasks:
Task T009: "Add PerplexityConfig model in src/config.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T010)
3. Complete Phase 3: User Story 1 (T011-T021)
4. **STOP and VALIDATE**: Run `product-ideas scrape --sources perplexity`
5. Verify results in database with source='perplexity'

### Incremental Delivery

1. Setup + Foundational → Infrastructure ready
2. Add User Story 1 → Basic Perplexity scraping works (MVP!)
3. Add User Story 2 → Focus-aware queries
4. Add User Story 3 → Full configurability
5. Add Observability → Usage tracking in status
6. Polish → Documentation validated

---

## Notes

- All changes are modifications to existing files (no new modules except PerplexityScraper class addition)
- Existing PerplexityClient (used in refinement) is reused - no duplication
- Each user story adds capability without breaking previous stories
- Stop at Phase 3 checkpoint for a working MVP
