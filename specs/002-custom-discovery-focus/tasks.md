# Tasks: Custom Discovery Focus

**Input**: Design documents from `/specs/002-custom-discovery-focus/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in spec - test tasks omitted per template guidelines.

**Organization**: Tasks grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root (existing structure)

---

## Phase 1: Setup

**Purpose**: Foundation for focus feature - no user story dependencies

- [x] T001 Add FocusPreset Pydantic model to src/config.py
- [x] T002 Define BUILTIN_PRESETS dict with 4 presets in src/config.py
- [x] T003 [P] Add focus and focus_preset fields to AnalysisConfig in src/config.py
- [x] T004 [P] Add presets field (dict) to AnalysisConfig in src/config.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core focus resolution logic that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Implement get_preset() function in src/config.py to lookup presets (built-in + user-defined)
- [x] T006 Implement validate_preset_names() to detect conflicts between user and built-in presets in src/config.py
- [x] T007 Implement resolve_focus() function in src/config.py (CLI > Config > Default resolution)
- [x] T008 Add focus_description column to analysis_runs table via migration in src/storage/database.py
- [x] T009 [P] Update AnalysisRun model to include focus_description field in src/storage/models.py
- [x] T010 Add {focus_context} placeholder to GAP_ANALYSIS_PROMPT in src/ai/prompts.py
- [x] T011 [P] Add {focus_context} placeholder to SUMMARIZE_PROMPT in src/ai/prompts.py
- [x] T012 [P] Add {focus_context} placeholder to CROSS_REFERENCE_PROMPT in src/ai/prompts.py
- [x] T013 [P] Add {focus_context} placeholder to PROPOSAL_PROMPT in src/ai/prompts.py
- [x] T014 Define DEFAULT_FOCUS_CONTEXT constant (dev-tools) in src/ai/prompts.py

**Checkpoint**: Focus resolution and prompt parameterization ready - user story implementation can begin

---

## Phase 3: User Story 1 - Config-Based Focus (Priority: P1) 🎯 MVP

**Goal**: Users can set focus via config file and see it applied to analysis

**Independent Test**: Edit config.yaml with `analysis.focus: "consumer apps"`, run `product-ideas run`, verify proposals reflect consumer focus

### Implementation for User Story 1

- [x] T015 [US1] Update Summarizer to accept focus_context parameter in src/analysis/summarizer.py
- [x] T016 [US1] Update GapAnalyzer to accept focus_context parameter in src/analysis/gap_analyzer.py
- [x] T017 [US1] Update ProposalGenerator to accept focus_context parameter in src/analysis/proposal_generator.py
- [x] T018 [US1] Update AnalysisPipeline.run() to resolve and pass focus through all stages in src/analysis/pipeline.py
- [x] T019 [US1] Store resolved focus_description in AnalysisRun when creating run in src/analysis/pipeline.py
- [x] T020 [US1] Update status command to display active focus in src/cli.py
- [x] T021 [US1] Add focus info to JSON output when --json flag used in src/cli.py

**Checkpoint**: User Story 1 complete - config-based focus works independently

---

## Phase 4: User Story 2 - Preset Categories (Priority: P2)

**Goal**: Users can select from built-in presets via config or see available presets

**Independent Test**: Set `analysis.focus_preset: consumer-lifestyle` in config, run analysis, verify preset's focus context is used

### Implementation for User Story 2

- [x] T022 [US2] Implement `product-ideas presets` command to list all presets in src/cli.py
- [x] T023 [US2] Add --json support to presets command in src/cli.py
- [x] T024 [US2] Add Rich table formatting for presets output in src/cli.py
- [x] T025 [US2] Update config loading to merge user presets with built-in presets in src/config.py
- [x] T026 [US2] Add validation error when user preset name conflicts with built-in in src/config.py
- [x] T027 [US2] Update resolve_focus() to handle focus_preset from config in src/config.py

**Checkpoint**: User Story 2 complete - presets list and config-based preset selection work

---

## Phase 5: User Story 3 - CLI Flags (Priority: P3)

**Goal**: Users can override focus via --focus or --focus-preset CLI flags

**Independent Test**: Run `product-ideas run --focus "pet apps"` and verify proposals reflect pet-related products

### Implementation for User Story 3

- [x] T028 [US3] Add --focus option to run command in src/cli.py
- [x] T029 [US3] Add --focus-preset option to run command in src/cli.py
- [x] T030 [US3] Add mutual exclusivity validation for --focus and --focus-preset in src/cli.py
- [x] T031 [US3] Add --focus and --focus-preset to analyze command in src/cli.py
- [x] T032 [US3] Add --focus and --focus-preset to generate command in src/cli.py
- [x] T033 [US3] Add empty focus warning (use default if whitespace-only) in src/cli.py
- [x] T034 [US3] Add focus truncation warning (>1000 chars) in src/cli.py
- [x] T035 [US3] Add invalid preset error with list of available presets in src/cli.py
- [x] T036 [US3] Display active focus at start of analysis runs in src/cli.py

**Checkpoint**: User Story 3 complete - all CLI flag functionality works

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation and refinements across all stories

- [x] T037 [P] Update README.md with focus configuration examples
- [x] T038 [P] Update config.yaml example file with focus options
- [x] T039 Validate quickstart.md scenarios work end-to-end
- [x] T040 [P] Add example custom presets to config.yaml.example

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-5)**: All depend on Foundational phase completion
  - User stories can proceed sequentially (P1 → P2 → P3)
  - US2 and US3 can technically run in parallel after US1, but sequential is simpler
- **Polish (Phase 6)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Builds on config loading from US1
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Extends CLI from US1/US2

### Within Each User Story

- Config/model changes before pipeline changes
- Pipeline changes before CLI changes
- Core implementation before edge case handling

### Parallel Opportunities

**Phase 1 (Setup)**:
- T003 and T004 can run in parallel (different fields in same class)

**Phase 2 (Foundational)**:
- T009, T011, T012, T013 can run in parallel (different prompts in same file, logically separate)
- T010, T011, T012, T013 can run in parallel (different prompts)

**Phase 6 (Polish)**:
- T037, T038, T040 can run in parallel (different documentation files)

---

## Parallel Example: Phase 2 Foundational

```bash
# After T005-T009 complete, launch prompt updates in parallel:
Task: "Add {focus_context} placeholder to GAP_ANALYSIS_PROMPT in src/ai/prompts.py"
Task: "Add {focus_context} placeholder to SUMMARIZE_PROMPT in src/ai/prompts.py"
Task: "Add {focus_context} placeholder to CROSS_REFERENCE_PROMPT in src/ai/prompts.py"
Task: "Add {focus_context} placeholder to PROPOSAL_PROMPT in src/ai/prompts.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T014) - CRITICAL
3. Complete Phase 3: User Story 1 (T015-T021)
4. **STOP and VALIDATE**: Test config-based focus independently
5. Deploy/demo if ready - users can now configure focus via config.yaml

### Incremental Delivery

1. Complete Setup + Foundational → Focus resolution ready
2. Add User Story 1 → Test → Deploy (MVP - config focus works!)
3. Add User Story 2 → Test → Deploy (presets command, preset selection)
4. Add User Story 3 → Test → Deploy (CLI flags for experimentation)
5. Each story adds convenience without breaking previous functionality

---

## Notes

- [P] tasks = different files or logically independent, no blocking dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently testable after completion
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Backward compatibility: existing configs work without focus field (defaults to dev-tools)
