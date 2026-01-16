# Implementation Plan: Enhanced Refinement Workflow

**Branch**: `004-enhanced-refinement-workflow` | **Date**: 2026-01-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-enhanced-refinement-workflow/spec.md`

## Summary

Enhance the existing proposal refinement workflow with a structured 5-stage pipeline (Research → Analyze → Conclude → Verify → Output), support for user-defined idea directions via `--idea` parameter, and comprehensive progress visibility. The enhancement builds on the existing `ProposalRefiner` class in `src/analysis/refiner.py`.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: Typer, Rich, Anthropic SDK, Pydantic, Tenacity, Perplexity API (existing)
**Storage**: JSON files for pipeline state (`refined-{id}.state.json`), SQLite for caching (existing)
**Testing**: pytest with mocked AI/Perplexity clients (existing pattern)
**Target Platform**: CLI (macOS, Linux, Windows)
**Project Type**: Single project (existing structure)
**Performance Goals**: Stage transitions visible within 1 second (SC-007)
**Constraints**: Max 3 verification searches by default (FR-012), backwards compatible (FR-009)
**Scale/Scope**: Single-user CLI tool, extends existing refiner

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Simplicity (YAGNI)

| Check | Status | Notes |
|-------|--------|-------|
| No features "for the future" | ✅ PASS | All features address immediate user needs from spec |
| No premature abstractions | ✅ PASS | Pipeline stages extend existing patterns (ProgressCallback, AnalysisStage) |
| Simplest solution that works | ✅ PASS | Extends existing `ProposalRefiner` rather than creating new system |

### II. Documentation-Driven

| Check | Status | Notes |
|-------|--------|-------|
| Spec document exists | ✅ PASS | `spec.md` with user stories, requirements, clarifications |
| User stories with acceptance criteria | ✅ PASS | 4 user stories with Given/When/Then scenarios |
| Will update docs when behavior changes | ✅ PASS | README updates planned as part of implementation |

### III. Rapid Prototyping

| Check | Status | Notes |
|-------|--------|-------|
| Working increments | ✅ PASS | 4 independent user stories can be delivered incrementally |
| Learning over polish | ✅ PASS | `--quick` flag allows fast iteration without full pipeline |
| Willing to discard | ✅ PASS | Building on proven existing refiner pattern |

**Gate Status**: ✅ PASSED - All constitution principles satisfied.

## Project Structure

### Documentation (this feature)

```text
specs/004-enhanced-refinement-workflow/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── cli-interface.md # CLI contract
└── tasks.md             # Phase 2 output (via /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── analysis/
│   ├── refiner.py           # Extend with RefinementPipeline
│   └── pipeline_stages.py   # NEW: Stage implementations
├── storage/
│   └── models.py            # Extend with new models
└── cli.py                   # Extend refine command

tests/
├── unit/
│   ├── test_refiner.py      # Extend existing tests
│   └── test_pipeline_stages.py  # NEW: Stage unit tests
└── integration/
    └── test_refinement_flow.py  # Extend with pipeline tests
```

**Structure Decision**: Single project structure (existing). New code integrates into existing `src/analysis/` and `src/storage/` modules. One new file (`pipeline_stages.py`) for stage implementations to keep refiner.py focused.

## Complexity Tracking

> No violations detected. No justifications required.

## Post-Design Constitution Re-Check

*Re-evaluated after Phase 1 design completion.*

### I. Simplicity (YAGNI) - Post-Design

| Check | Status | Notes |
|-------|--------|-------|
| No features "for the future" | ✅ PASS | Data model contains only fields needed by spec requirements |
| No premature abstractions | ✅ PASS | One new file (`pipeline_stages.py`), extends existing models |
| Simplest solution that works | ✅ PASS | State machine approach, rule-based confidence scoring |

### II. Documentation-Driven - Post-Design

| Check | Status | Notes |
|-------|--------|-------|
| Design artifacts complete | ✅ PASS | research.md, data-model.md, contracts/, quickstart.md |
| CLI contract defined | ✅ PASS | All new options documented with examples |
| Data model documented | ✅ PASS | All entities, relationships, state transitions |

### III. Rapid Prototyping - Post-Design

| Check | Status | Notes |
|-------|--------|-------|
| Incremental delivery possible | ✅ PASS | US1 (idea param) can ship before US2 (full pipeline) |
| Quick iteration supported | ✅ PASS | `--quick` flag designed for fast feedback |
| Minimal new dependencies | ✅ PASS | No new packages, extends existing infrastructure |

**Post-Design Gate Status**: ✅ PASSED - Design adheres to constitution principles.

## Generated Artifacts

| Artifact | Path | Status |
|----------|------|--------|
| Implementation Plan | `specs/004-enhanced-refinement-workflow/plan.md` | ✅ Complete |
| Research | `specs/004-enhanced-refinement-workflow/research.md` | ✅ Complete |
| Data Model | `specs/004-enhanced-refinement-workflow/data-model.md` | ✅ Complete |
| CLI Contract | `specs/004-enhanced-refinement-workflow/contracts/cli-interface.md` | ✅ Complete |
| Quickstart | `specs/004-enhanced-refinement-workflow/quickstart.md` | ✅ Complete |
| Agent Context | `CLAUDE.md` | ✅ Updated |

## Next Steps

Run `/speckit.tasks` to generate implementation tasks from this plan.
