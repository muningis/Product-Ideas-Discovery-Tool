# Implementation Plan: Custom Discovery Focus

**Branch**: `002-custom-discovery-focus` | **Date**: 2026-01-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-custom-discovery-focus/spec.md`

## Summary

Add configurable discovery focus to the product idea tool, allowing users to specify what types of products to look for (consumer apps, group activities, everyday problems) instead of only developer tools. Focus is injected as context into existing AI prompts using a single parameterized template approach.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: Typer (CLI), Rich (terminal UI), Anthropic SDK, Pydantic (validation), SQLite-utils, PyYAML
**Storage**: SQLite (existing `~/.product-ideas/data.db`)
**Testing**: pytest
**Target Platform**: CLI (cross-platform)
**Project Type**: Single project (existing structure)
**Performance Goals**: N/A (config change takes effect on next run)
**Constraints**: Backward compatible with existing config files
**Scale/Scope**: Single user CLI tool

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Simplicity (YAGNI)

| Checkpoint | Status | Notes |
|------------|--------|-------|
| No speculative features | ✅ Pass | Only implementing what spec requires: config field, 4 presets, CLI flags |
| No premature abstractions | ✅ Pass | Using existing Pydantic config pattern, injecting focus as string into prompts |
| Simplest solution | ✅ Pass | Single parameterized template vs multiple templates - chosen per clarification |

### II. Documentation-Driven

| Checkpoint | Status | Notes |
|------------|--------|-------|
| Spec created before code | ✅ Pass | spec.md completed with clarifications |
| User stories with acceptance criteria | ✅ Pass | 3 user stories with Given/When/Then |
| Docs updated with behavior | ⏳ Pending | Will update README after implementation |

### III. Rapid Prototyping

| Checkpoint | Status | Notes |
|------------|--------|-------|
| Working increments | ✅ Plan | P1 (config) → P2 (presets) → P3 (CLI flags) |
| Learning over polish | ✅ Plan | Minimal viable focus injection first |

**Gate Result**: ✅ PASS - No violations requiring justification

## Project Structure

### Documentation (this feature)

```text
specs/002-custom-discovery-focus/
├── spec.md              # Feature specification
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
├── __init__.py
├── cli.py               # MODIFY: Add --focus, --focus-preset flags
├── config.py            # MODIFY: Add FocusPreset model, focus/presets fields to AnalysisConfig
├── ai/
│   ├── __init__.py
│   ├── client.py
│   └── prompts.py       # MODIFY: Parameterize prompts with focus context
├── analysis/
│   ├── __init__.py
│   ├── pipeline.py      # MODIFY: Pass focus through pipeline
│   ├── summarizer.py    # MODIFY: Accept focus parameter
│   ├── gap_analyzer.py  # MODIFY: Accept focus parameter
│   └── proposal_generator.py  # MODIFY: Accept focus parameter
└── storage/
    ├── database.py      # MODIFY: Store focus in analysis_runs
    └── models.py        # MODIFY: Add focus field to AnalysisRun

tests/
├── unit/
│   ├── test_config.py   # ADD: Focus config tests
│   └── test_presets.py  # ADD: Preset validation tests
└── integration/
    └── test_cli.py      # ADD: Focus CLI flag tests
```

**Structure Decision**: Extends existing single-project structure. No new directories needed.

## Post-Design Constitution Re-Check

*Re-evaluated after Phase 1 design completion.*

### I. Simplicity (YAGNI) - Re-Check

| Checkpoint | Status | Notes |
|------------|--------|-------|
| No speculative features | ✅ Pass | Design adds only: 1 config class, 4 presets, 2 CLI flags, 1 new command |
| No premature abstractions | ✅ Pass | FocusPreset is a simple dataclass, no inheritance hierarchy |
| Simplest solution | ✅ Pass | String injection into prompts, no template engine added |

### II. Documentation-Driven - Re-Check

| Checkpoint | Status | Notes |
|------------|--------|-------|
| Design artifacts complete | ✅ Pass | research.md, data-model.md, contracts/, quickstart.md created |
| Contracts defined | ✅ Pass | CLI interface contract with all options documented |
| User documentation | ✅ Pass | quickstart.md provides usage examples |

### III. Rapid Prototyping - Re-Check

| Checkpoint | Status | Notes |
|------------|--------|-------|
| Incremental delivery | ✅ Pass | P1 can ship alone (config focus), P2/P3 add convenience |
| Minimal viable scope | ✅ Pass | Core feature is 1 string field + prompt injection |

**Post-Design Gate Result**: ✅ PASS - Design adheres to constitution principles

## Generated Artifacts

| Artifact | Path | Status |
|----------|------|--------|
| Research | `specs/002-custom-discovery-focus/research.md` | ✅ Complete |
| Data Model | `specs/002-custom-discovery-focus/data-model.md` | ✅ Complete |
| CLI Contract | `specs/002-custom-discovery-focus/contracts/cli-interface.md` | ✅ Complete |
| Quickstart | `specs/002-custom-discovery-focus/quickstart.md` | ✅ Complete |

## Next Steps

Run `/speckit.tasks` to generate implementation tasks from this plan.
