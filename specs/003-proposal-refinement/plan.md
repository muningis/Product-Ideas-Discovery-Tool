# Implementation Plan: Proposal Refinement & Enhanced Output

**Branch**: `003-proposal-refinement` | **Date**: 2026-01-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-proposal-refinement/spec.md`

## Summary

Add proposal refinement capability with web search integration (Perplexity API), standardize proposal templates with 5 required sections (Problem Definition, Proposed Solution, Target User, Hackathon Scope, Success Criteria), improve CLI output with per-source progress display, and add mock AI client for testing.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: Typer, Rich, Anthropic SDK, Pydantic, SQLite-utils, Tenacity, Requests (existing); Perplexity API client (new)
**Storage**: SQLite (`~/.product-ideas/data.db`) - existing
**Testing**: pytest with pytest-asyncio, pytest-cov, respx (for HTTP mocking)
**Target Platform**: CLI (macOS/Linux)
**Project Type**: Single project (existing structure)
**Performance Goals**: Refinement under 60 seconds (excluding web search), real-time progress display
**Constraints**: Smart rate limiting to avoid IP blocking, max 3 retries for failed requests
**Scale/Scope**: Single-user CLI tool

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Simplicity (YAGNI) ✅

| Check | Status | Notes |
|-------|--------|-------|
| No speculative features | ✅ | All features directly requested |
| No premature abstractions | ✅ | Extending existing patterns (AIClient, scrapers) |
| Simplest solution | ✅ | Perplexity API is direct integration, mock via dependency injection |

### II. Documentation-Driven ✅

| Check | Status | Notes |
|-------|--------|-------|
| Spec exists before code | ✅ | spec.md completed with clarifications |
| User stories with acceptance criteria | ✅ | 4 user stories with scenarios |
| README updates planned | ✅ | FR-010 requires template variable documentation |

### III. Rapid Prototyping ✅

| Check | Status | Notes |
|-------|--------|-------|
| Incremental delivery | ✅ | User stories are independently testable |
| Learning over polish | ✅ | MVP approach with clear P1/P2 priorities |
| Timeboxed work | ✅ | Scope bounded by Out of Scope section |

**Gate Status**: PASSED - No violations

## Project Structure

### Documentation (this feature)

```text
specs/003-proposal-refinement/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── cli-interface.md # CLI commands and options
└── tasks.md             # Phase 2 output (via /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── ai/
│   ├── client.py        # Extend: Add MockAIClient
│   └── prompts.py       # Update: Refinement prompts
├── analysis/
│   ├── pipeline.py      # Update: Progress callbacks
│   ├── proposal_generator.py  # Update: New template sections
│   └── refiner.py       # NEW: Proposal refinement logic
├── scrapers/
│   └── perplexity.py    # NEW: Perplexity API client
├── output/
│   └── renderer.py      # Update: New template variables
├── cli.py               # Update: refine command, verbose progress
├── config.py            # Update: PERPLEXITY_API_KEY env var
└── storage/
    └── models.py        # Update: RefinementResult model

templates/
└── proposal.md          # Update: New required sections

tests/
├── unit/
│   ├── test_refiner.py       # NEW
│   ├── test_perplexity.py    # NEW
│   └── test_mock_ai.py       # NEW
├── integration/
│   └── test_refinement_flow.py  # NEW
└── conftest.py          # Update: Mock AI fixtures
```

**Structure Decision**: Extend existing single-project structure. New files for refinement (refiner.py, perplexity.py) follow established patterns.

## Complexity Tracking

> No violations - table not needed

## Phase Summary

| Phase | Output | Status |
|-------|--------|--------|
| Phase 0 | research.md | Pending |
| Phase 1 | data-model.md, contracts/, quickstart.md | Pending |
| Phase 2 | tasks.md | Via /speckit.tasks |
