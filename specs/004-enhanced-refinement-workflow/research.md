# Research: Enhanced Refinement Workflow

**Feature**: 004-enhanced-refinement-workflow
**Date**: 2026-01-16

## Research Tasks

### 1. Pipeline State Persistence Pattern

**Question**: Best practice for persisting intermediate pipeline state in Python CLI tools?

**Decision**: JSON file with structured schema

**Rationale**:
- Matches existing pattern (report JSON sidecars, refinement output JSON)
- Human-readable for debugging
- Easy to version and migrate schema
- No additional dependencies needed (Python `json` module)
- Supports atomic write with temp file rename pattern

**Alternatives Considered**:
- SQLite: Overkill for single-run state, adds complexity
- Pickle: Not human-readable, security concerns with untrusted data
- YAML: Slower parsing, no significant benefit over JSON

**Implementation Notes**:
- File pattern: `refined-{id}.state.json` in output directory
- Include schema version for future migrations
- Use `tempfile` + rename for atomic writes to prevent corruption

### 2. Multi-Stage Pipeline Architecture

**Question**: How to structure a 5-stage sequential pipeline that supports resumption?

**Decision**: State machine with explicit stage transitions and checkpoint persistence

**Rationale**:
- Each stage has clear input/output contract
- State object carries accumulated data between stages
- Checkpoint after each stage enables resumption
- Existing `ProgressCallback` pattern provides progress hooks

**Alternatives Considered**:
- Async pipeline with queues: Over-engineered for sequential stages
- Generator/yield pattern: Makes resumption from disk harder
- Class per stage: Adds indirection without benefit (we have < 10 stages)

**Implementation Notes**:
- Enum for stage names: `RESEARCH`, `ANALYZE`, `CONCLUDE`, `VERIFY`, `OUTPUT`
- PipelineState dataclass accumulates results
- Each stage is a method that takes state, returns updated state
- Checkpoint written after each stage completion

### 3. Verification Query Generation

**Question**: How to generate verification queries that test conclusions rather than confirm them?

**Decision**: Prompt engineering with explicit anti-confirmation bias instructions

**Rationale**:
- Existing AI client infrastructure can be reused
- Prompt can instruct AI to generate queries that could contradict conclusions
- Include "counter-evidence" and "alternative explanation" query patterns

**Alternatives Considered**:
- Template-based queries: Too rigid, misses context
- Multiple AI calls with different prompts: More expensive, marginal benefit
- Rule-based negation: Doesn't capture semantic nuance

**Implementation Notes**:
- New prompt template `VERIFICATION_QUERIES_PROMPT` in `prompts.py`
- Instruct AI to generate 2 types of queries per conclusion:
  1. Confirming query (standard validation)
  2. Challenging query (seeks counter-evidence)
- Limit to 3 conclusions max to control API costs

### 4. Confidence Level Calculation

**Question**: How to implement three-tier confidence scoring (High/Medium/Low)?

**Decision**: Rule-based scoring from verification results

**Rationale**:
- Simple, deterministic, testable
- No AI inference needed for scoring itself
- Clear criteria defined in spec clarifications

**Alternatives Considered**:
- AI-based confidence scoring: Subjective, harder to test, more expensive
- Numeric scores: Spec explicitly chose three-tier for simplicity

**Implementation Notes**:
```
High: verification_succeeded AND contradiction_count == 0
Medium: verification_succeeded AND contradiction_count > 0
        OR verification_failed AND evidence_count > 0
Low: verification_failed AND (evidence_count == 0 OR contradiction_count > evidence_count)
```

### 5. Quick Mode Implementation

**Question**: How to implement `--quick` flag that skips Analyze and Verify stages?

**Decision**: Stage skip list in pipeline configuration

**Rationale**:
- Clean separation: flag sets skip list, pipeline respects it
- Testable: can verify correct stages are skipped
- Extensible: could add other skip patterns later if needed

**Alternatives Considered**:
- Separate "quick pipeline" class: Duplicates code
- Conditional logic per stage: Harder to test, scattered logic

**Implementation Notes**:
- `RefinementPipeline.__init__` accepts `skip_stages: list[Stage]`
- `--quick` flag sets `skip_stages=[ANALYZE, VERIFY]`
- Skipped stages log a message and pass state through unchanged
- Quick mode still produces valid output (Research feeds Conclude directly)

### 6. User Idea Integration

**Question**: How to incorporate user-provided `--idea` into the refinement flow?

**Decision**: Inject idea into Research stage context, use throughout pipeline

**Rationale**:
- Idea shapes initial queries (Research stage)
- Idea influences pattern matching (Analyze stage)
- Idea is validated against evidence (Conclude stage)
- Natural flow: idea is context, not separate processing

**Alternatives Considered**:
- Post-process: Apply idea filter after pipeline (loses integration)
- Parallel track: Run idea-focused and original in parallel (expensive, complex)

**Implementation Notes**:
- `PipelineState.user_idea: Optional[str]` field
- Research stage: include idea in query generation prompt
- Conclude stage: evaluate idea alignment with evidence
- Output stage: highlight idea-evidence matches/mismatches

## Summary

All technical decisions favor simplicity and leverage existing patterns:

| Area | Decision | Complexity Impact |
|------|----------|-------------------|
| State Persistence | JSON files | Minimal (existing pattern) |
| Pipeline Architecture | State machine | Low (simple methods) |
| Verification Queries | AI prompts | Low (existing AI client) |
| Confidence Scoring | Rule-based | Minimal (deterministic) |
| Quick Mode | Skip list | Minimal (config flag) |
| User Idea | Context injection | Low (augments existing flow) |

No NEEDS CLARIFICATION items remain. Ready for Phase 1.
