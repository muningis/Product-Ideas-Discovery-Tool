# Tasks: Enhanced Refinement Workflow

**Input**: Design documents from `/specs/004-enhanced-refinement-workflow/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli-interface.md

**Tests**: Included per existing project patterns (pytest with mocked AI clients)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root (existing structure)

---

## Phase 1: Setup

**Purpose**: Add new enums, models, and prompts to support the enhanced pipeline

- [x] T001 Add PipelineStage enum to src/storage/models.py (RESEARCH, ANALYZE, CONCLUDE, VERIFY, OUTPUT)
- [x] T002 [P] Add ConfidenceLevel enum to src/storage/models.py (HIGH, MEDIUM, LOW)
- [x] T003 [P] Add Conclusion model to src/storage/models.py per data-model.md
- [x] T004 [P] Add VerificationResult model to src/storage/models.py per data-model.md
- [x] T005 Add PipelineState model to src/storage/models.py per data-model.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T006 Extend ProductProposal model with conclusions, evidence_confidence, idea_alignment_score fields in src/storage/models.py
- [x] T007 [P] Extend RefinementResult model with pipeline_state_path, stages_completed, stages_skipped, was_resumed, conclusions fields in src/storage/models.py
- [x] T008 [P] Add VERIFICATION_QUERIES_PROMPT to src/ai/prompts.py for generating verification search queries
- [x] T009 [P] Add ANALYZE_THEMES_PROMPT to src/ai/prompts.py for pattern extraction
- [x] T010 [P] Add FORM_CONCLUSIONS_PROMPT to src/ai/prompts.py for hypothesis formation
- [x] T011 Create src/analysis/pipeline_stages.py with base stage structure and type definitions
- [x] T012 [P] Add mock fixtures for PipelineState and Conclusion models in tests/conftest.py

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - User-Defined Idea Proposals (Priority: P1) 🎯 MVP

**Goal**: Users can provide their own specific product idea direction via `--idea` parameter when refining proposals

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1 --idea "Test idea"` and verify the refined proposal incorporates the user's idea direction

### Tests for User Story 1

- [x] T013 [P] [US1] Create test for --idea parameter parsing in tests/unit/test_cli.py
- [x] T014 [P] [US1] Create test for idea incorporation into research queries in tests/unit/test_refiner.py
- [x] T015 [P] [US1] Create test for idea-evidence alignment scoring in tests/unit/test_refiner.py

### Implementation for User Story 1

- [x] T016 [US1] Add `--idea` parameter to refine command in src/cli.py (max 500 chars validation)
- [x] T017 [US1] Update ProposalRefiner.generate_search_queries to incorporate user idea in src/analysis/refiner.py
- [x] T018 [US1] Add idea_alignment calculation to ProposalRefiner.generate_refined_proposal in src/analysis/refiner.py
- [x] T019 [US1] Update output rendering to highlight idea-evidence alignments in src/analysis/refiner.py
- [x] T020 [US1] Ensure backwards compatibility - refine without --idea works as before per FR-009

**Checkpoint**: User Story 1 complete - users can provide idea direction for refinement

---

## Phase 4: User Story 2 - Multi-Stage Research Pipeline (Priority: P1)

**Goal**: Refinement follows 5 sequential stages: Research → Analyze → Conclude → Verify → Output

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1 --verbose` and verify all 5 stages execute in order

### Tests for User Story 2

- [x] T021 [P] [US2] Create test for RefinementPipeline stage execution order in tests/unit/test_pipeline_stages.py
- [x] T022 [P] [US2] Create test for PipelineState transitions in tests/unit/test_pipeline_stages.py
- [x] T023 [P] [US2] Create test for stage checkpoint persistence in tests/unit/test_pipeline_stages.py
- [x] T024 [P] [US2] Create integration test for full pipeline flow in tests/integration/test_refinement_flow.py

### Implementation for User Story 2

- [x] T025 [US2] Implement Research stage in src/analysis/pipeline_stages.py (web search data gathering)
- [x] T026 [US2] Implement Analyze stage in src/analysis/pipeline_stages.py (pattern identification)
- [x] T027 [US2] Implement Conclude stage in src/analysis/pipeline_stages.py (hypothesis formation)
- [x] T028 [US2] Implement Verify stage in src/analysis/pipeline_stages.py (conclusion validation)
- [x] T029 [US2] Implement Output stage in src/analysis/pipeline_stages.py (proposal generation)
- [x] T030 [US2] Create RefinementPipeline class in src/analysis/refiner.py to orchestrate stages
- [x] T031 [US2] Implement state persistence (save/load PipelineState to JSON) in src/analysis/refiner.py
- [x] T032 [US2] Add `--quick` flag to skip Analyze and Verify stages per FR-008 in src/cli.py
- [x] T033 [US2] Add `--resume` flag to resume from saved state per FR-010 in src/cli.py

**Checkpoint**: User Story 2 complete - full 5-stage pipeline executes with state persistence

---

## Phase 5: User Story 3 - Verification-Driven Search (Priority: P2)

**Goal**: Generate targeted search queries to verify or challenge conclusions formed during analysis

**Independent Test**: Run with `--verbose` and verify Verify stage queries differ from Research queries and target specific conclusions

### Tests for User Story 3

- [x] T034 [P] [US3] Create test for verification query generation per conclusion in tests/unit/test_pipeline_stages.py
- [x] T035 [P] [US3] Create test for confidence level calculation rules in tests/unit/test_pipeline_stages.py
- [x] T036 [P] [US3] Create test for contradicting evidence detection in tests/unit/test_pipeline_stages.py

### Implementation for User Story 3

- [x] T037 [US3] Implement generate_verification_queries method in src/analysis/pipeline_stages.py
- [x] T038 [US3] Implement confidence level calculation (High/Medium/Low rules) in src/analysis/pipeline_stages.py
- [x] T039 [US3] Update Verify stage to track confirming vs contradicting evidence in src/analysis/pipeline_stages.py
- [x] T040 [US3] Limit verification searches to configurable max (default 3) per FR-012 in src/analysis/pipeline_stages.py
- [x] T041 [US3] Update conclusions with verification status after Verify stage in src/analysis/pipeline_stages.py

**Checkpoint**: User Story 3 complete - verification searches validate conclusions with confidence scoring

---

## Phase 6: User Story 4 - Stage-by-Stage Progress Visibility (Priority: P2)

**Goal**: Users see detailed progress for each pipeline stage with findings summaries

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1` and verify console shows stage names, progress, and intermediate findings

### Tests for User Story 4

- [x] T042 [P] [US4] Create test for progress event emission at each stage in tests/unit/test_pipeline_stages.py
- [x] T043 [P] [US4] Create test for verbose output formatting in tests/unit/test_cli.py

### Implementation for User Story 4

- [x] T044 [US4] Add progress callbacks to each pipeline stage in src/analysis/pipeline_stages.py
- [x] T045 [US4] Implement RichPipelineProgress display class in src/cli.py for stage visualization
- [x] T046 [US4] Add stage summary output (facts found, themes identified, conclusions formed) in src/cli.py
- [x] T047 [US4] Add verbose mode (`--verbose`) detailed intermediate results per FR-006 in src/cli.py
- [x] T048 [US4] Add final summary (stages completed, conclusions count by confidence, elapsed time) in src/cli.py

**Checkpoint**: User Story 4 complete - detailed progress visibility during refinement

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, validation, and cleanup

- [x] T049 Update README.md with new --idea, --quick, --resume options and examples
- [x] T050 [P] Update README.md with pipeline stages documentation
- [x] T051 [P] Run full test suite with coverage report (`pytest --cov=src --cov-report=html`)
- [x] T052 [P] Run linting and fix any issues (`ruff check . --fix`)
- [x] T053 Verify SC-001: User idea direction reflected in refined proposals
- [x] T054 Verify SC-002: All 5 pipeline stages execute with progress visibility
- [x] T055 Verify SC-005: Pipeline interruptions can be resumed from last completed stage
- [x] T056 Verify SC-006: Backwards compatibility - existing refine tests pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phases 3-6)**: All depend on Foundational phase completion
  - US1 and US2 are both P1 priority - implement US1 first for MVP, then US2
  - US3 and US4 are both P2 priority - can run in parallel after US1/US2
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Depends on T001-T012 (enums, models, prompts) - MVP functionality
- **User Story 2 (P1)**: Depends on T001-T012 - Can start after US1 or in parallel
- **User Story 3 (P2)**: Depends on US2 (needs pipeline stages to exist)
- **User Story 4 (P2)**: Depends on US2 (needs pipeline stages to add progress to)

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Models/enums before services
- Services before CLI commands
- Core implementation before integration

### Parallel Opportunities

**Phase 1 (partial parallel)**:
- T002, T003, T004 can run in parallel after T001

**Phase 2 (partial parallel)**:
- T007, T008, T009, T010, T012 can run in parallel after T006

**Phase 3 - US1 (tests parallel)**:
- T013, T014, T015 can run in parallel (tests)

**Phase 4 - US2 (tests parallel)**:
- T021, T022, T023, T024 can run in parallel (tests)

**Phase 5 - US3 (tests parallel)**:
- T034, T035, T036 can run in parallel (tests)

**Phase 6 - US4 (tests parallel)**:
- T042, T043 can run in parallel (tests)

**Phase 7 (partial parallel)**:
- T050, T051, T052 can run in parallel

---

## Parallel Example: User Story 2

```bash
# Launch tests for User Story 2 together:
Task: "Create test for RefinementPipeline stage execution order in tests/unit/test_pipeline_stages.py"
Task: "Create test for PipelineState transitions in tests/unit/test_pipeline_stages.py"
Task: "Create test for stage checkpoint persistence in tests/unit/test_pipeline_stages.py"
Task: "Create integration test for full pipeline flow in tests/integration/test_refinement_flow.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T005)
2. Complete Phase 2: Foundational (T006-T012)
3. Complete Phase 3: User Story 1 (T013-T020)
4. **STOP and VALIDATE**: Test `product-ideas refine --idea "test"` command works
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add User Story 1 → `--idea` parameter works → Deploy/Demo (MVP!)
3. Add User Story 2 → Full 5-stage pipeline → Deploy/Demo
4. Add User Story 3 → Verification searches with confidence → Deploy/Demo
5. Add User Story 4 → Rich progress display → Deploy/Demo
6. Polish phase → Production ready

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
