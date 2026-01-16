# Tasks: Proposal Refinement & Enhanced Output

**Input**: Design documents from `/specs/003-proposal-refinement/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli-interface.md

**Tests**: Test tasks included per FR-009 (mock AI for testing requirement)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root (existing structure)

---

## Phase 1: Setup

**Purpose**: Add new dependencies and configuration

- [x] T001 Add `perplexityai` to dependencies in pyproject.toml
- [x] T002 [P] Add PERPLEXITY_API_KEY to EnvSettings in src/config.py
- [x] T003 [P] Add ProgressStatus enum to src/storage/models.py
- [x] T004 [P] Add REFINE stage to AnalysisStage enum in src/storage/models.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core models and infrastructure that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Add WebSearchResult model to src/storage/models.py
- [x] T006 Add ProgressEvent model to src/storage/models.py
- [x] T007 Add RefinementResult model to src/storage/models.py
- [x] T008 Extend ProductProposal model with hackathon_scope, success_criteria, original_proposal_id, is_refined, web_search_evidence fields in src/storage/models.py
- [x] T009 [P] Create PerplexityClient class in src/scrapers/perplexity.py with retry logic using tenacity
- [x] T010 [P] Create MockAIClient class in src/ai/client.py following AIClientProtocol pattern
- [x] T011 [P] Add mock AI fixtures to tests/conftest.py

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Refine Existing Proposal (Priority: P1) 🎯 MVP

**Goal**: Users can select a proposal from an existing report and refine it with web search research

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1` and verify refined proposal is created with web search evidence

### Tests for User Story 1

- [x] T012 [P] [US1] Create test for proposal loading from report in tests/unit/test_refiner.py
- [x] T013 [P] [US1] Create test for Perplexity web search integration in tests/unit/test_perplexity.py
- [x] T014 [P] [US1] Create integration test for full refinement flow in tests/integration/test_refinement_flow.py

### Implementation for User Story 1

- [x] T015 [US1] Create ProposalRefiner class in src/analysis/refiner.py with load_proposal_from_report method
- [x] T016 [US1] Implement generate_search_queries method in src/analysis/refiner.py to create Perplexity queries from proposal
- [x] T017 [US1] Implement perform_web_search method in src/analysis/refiner.py using PerplexityClient with retry logic
- [x] T018 [US1] Implement analyze_search_results method in src/analysis/refiner.py to extract evidence from search results
- [x] T019 [US1] Implement generate_refined_proposal method in src/analysis/refiner.py to create enhanced proposal
- [x] T020 [US1] Add REFINE_PROPOSAL_PROMPT to src/ai/prompts.py for AI-assisted refinement
- [x] T021 [US1] Implement write_refined_output method in src/analysis/refiner.py for separate file output with referential ID
- [x] T022 [US1] Add `refine` command to src/cli.py with --from-report, --proposal, --output, --queries options
- [x] T023 [US1] Add error handling for missing proposal, missing API key, web search failures in refine command
- [x] T024 [US1] Add JSON output mode (--json) support to refine command in src/cli.py

**Checkpoint**: User Story 1 complete - proposal refinement with web search works independently

---

## Phase 4: User Story 2 - Standardized Proposal Template (Priority: P1)

**Goal**: All proposals include Problem Definition, Proposed Solution, Target User, Hackathon Scope, Success Criteria sections

**Independent Test**: Generate any proposal and verify all 5 required sections are present with content

### Tests for User Story 2

- [x] T025 [P] [US2] Create test for template validation in tests/unit/test_renderer.py
- [x] T026 [P] [US2] Create test for variable replacement completeness in tests/unit/test_proposal_generator.py

### Implementation for User Story 2

- [x] T027 [US2] Update templates/proposal.md with new required sections (Problem Definition, Proposed Solution, Target User, Hackathon Scope, Success Criteria)
- [x] T028 [US2] Add {{hackathon_scope}} and {{success_criteria}} placeholders to _fill_template method in src/analysis/proposal_generator.py
- [x] T029 [US2] Add template validation function to src/output/renderer.py that checks all required placeholders exist
- [x] T030 [US2] Update proposal generation to populate hackathon_scope and success_criteria fields in src/analysis/proposal_generator.py
- [x] T031 [US2] Add PROPOSAL_PROMPT updates for hackathon_scope and success_criteria generation in src/ai/prompts.py
- [x] T032 [US2] Add validation warning if any placeholder is not replaced in src/output/renderer.py
- [x] T033 [US2] Document all template variables in README.md under new "Template Variables" section

**Checkpoint**: User Story 2 complete - all proposals have standardized 5 required sections

---

## Phase 5: User Story 3 - Verbose Analysis Progress (Priority: P2)

**Goal**: Users see progress for each source (reddit, hackernews, producthunt, twitter) during analysis with item-level detail

**Independent Test**: Run `product-ideas run` and verify each source shows individual progress updates

### Tests for User Story 3

- [x] T034 [P] [US3] Create test for progress callback functionality in tests/unit/test_pipeline.py

### Implementation for User Story 3

- [x] T035 [US3] Define ProgressCallback type alias in src/analysis/pipeline.py
- [x] T036 [US3] Add on_progress parameter to AnalysisPipeline.run method in src/analysis/pipeline.py
- [ ] T037 [US3] Add progress callbacks to scraper methods in src/scrapers/base.py for per-item updates (deferred)
- [ ] T038 [US3] Update reddit scraper to emit progress events in src/scrapers/reddit.py (deferred)
- [ ] T039 [P] [US3] Update hackernews scraper to emit progress events in src/scrapers/hackernews.py (deferred)
- [ ] T040 [P] [US3] Update producthunt scraper to emit progress events in src/scrapers/producthunt.py (deferred)
- [ ] T041 [P] [US3] Update twitter scraper to emit progress events in src/scrapers/twitter.py (deferred)
- [x] T042 [US3] Add progress callbacks to each analysis stage (summarize, cross_reference, validate, gaps, proposal) in src/analysis/pipeline.py
- [x] T043 [US3] Create RichProgressDisplay class in src/cli.py using Rich console.status for live updates
- [x] T044 [US3] Update run command to use RichProgressDisplay with nested source/item progress in src/cli.py
- [x] T045 [US3] Add summary statistics display after each source completes in src/cli.py

**Checkpoint**: User Story 3 complete - verbose progress display shows each source being analyzed

---

## Phase 6: User Story 4 - Mock AI for Testing (Priority: P2)

**Goal**: Test suite uses mock AI responses with zero API token consumption

**Independent Test**: Run `pytest` and verify no API calls are made while tests pass

### Tests for User Story 4

- [x] T046 [P] [US4] Create test verifying MockAIClient returns deterministic responses in tests/unit/test_mock_ai.py
- [x] T047 [P] [US4] Create test verifying no real API calls during test run in tests/unit/test_mock_ai.py

### Implementation for User Story 4

- [x] T048 [US4] Add MockPerplexityClient class in src/scrapers/perplexity.py for testing (completed in Phase 2)
- [x] T049 [US4] Add mock_perplexity_client fixture to tests/conftest.py (completed in Phase 2)
- [x] T050 [US4] Update existing tests to use mock_ai_client fixture in tests/ (tests already use fixtures)
- [x] T051 [US4] Add sample response fixtures for proposal refinement in tests/fixtures/ (in conftest.py)
- [x] T052 [US4] Verify test suite passes with --no-cov first, then with coverage in tests/

**Checkpoint**: User Story 4 complete - tests run without consuming API tokens

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final integration and documentation

- [x] T053 Update README.md with refine command documentation and examples
- [ ] T054 Add quickstart.md validation test to verify setup instructions work (deferred)
- [x] T055 [P] Run full test suite with coverage report (`pytest --cov=src --cov-report=html`) - 158 tests pass, 39% coverage
- [x] T056 [P] Run linting and fix any issues (`ruff check . --fix`) - All checks passed
- [x] T057 Verify SC-002: All generated proposals contain 5 required sections - Tests verify this in test_proposal_generator.py
- [x] T058 Verify SC-003: Test suite runs with zero API consumption - MockAIClient tests verify this
- [x] T059 Verify SC-005: All template variables are replaced (0 unreplaced) - check_unreplaced_placeholders function + tests

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phases 3-6)**: All depend on Foundational phase completion
  - US1 and US2 are both P1 priority - can run in parallel
  - US3 and US4 are both P2 priority - can run in parallel after US1/US2
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Depends on T005-T011 (models, PerplexityClient, MockAIClient)
- **User Story 2 (P1)**: Depends on T008 (extended ProductProposal) - Can run parallel with US1
- **User Story 3 (P2)**: Depends on T006 (ProgressEvent model) - Can start after foundational
- **User Story 4 (P2)**: Depends on T010-T011 (MockAIClient, fixtures) - Can start after foundational

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Models/clients before services
- Services before CLI commands
- Core implementation before integration

### Parallel Opportunities

**Phase 1 (all parallel)**:
- T002, T003, T004 can run in parallel

**Phase 2 (partial parallel)**:
- T009, T010, T011 can run in parallel after T005-T008

**Phase 3 - US1 (partial parallel)**:
- T012, T013, T014 can run in parallel (tests)
- T015-T024 are sequential (implementation depends on previous)

**Phase 4 - US2 (partial parallel)**:
- T025, T026 can run in parallel (tests)

**Phase 5 - US3 (partial parallel)**:
- T038, T039, T040, T041 can run in parallel (scraper updates)

**Phase 6 - US4 (partial parallel)**:
- T046, T047 can run in parallel (tests)

**Phase 7 (partial parallel)**:
- T055, T056 can run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch tests for User Story 1 together:
Task: "Create test for proposal loading from report in tests/unit/test_refiner.py"
Task: "Create test for Perplexity web search integration in tests/unit/test_perplexity.py"
Task: "Create integration test for full refinement flow in tests/integration/test_refinement_flow.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T011)
3. Complete Phase 3: User Story 1 (T012-T024)
4. **STOP and VALIDATE**: Test `product-ideas refine` command works
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add User Story 1 → Proposal refinement works → Deploy/Demo (MVP!)
3. Add User Story 2 → Standardized templates → Deploy/Demo
4. Add User Story 3 → Verbose progress → Deploy/Demo
5. Add User Story 4 → Mock AI for tests → Deploy/Demo
6. Polish phase → Production ready

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
