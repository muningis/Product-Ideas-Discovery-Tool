# Data Model: Enhanced Refinement Workflow

**Feature**: 004-enhanced-refinement-workflow
**Date**: 2026-01-16

## New Entities

### PipelineStage (Enum)

Represents the 5 stages of the enhanced refinement pipeline.

```
PipelineStage:
  - RESEARCH: Initial web search data gathering
  - ANALYZE: Pattern identification and theme extraction
  - CONCLUDE: Hypothesis formation from analysis
  - VERIFY: Conclusion validation via targeted searches
  - OUTPUT: Final proposal generation
```

**Notes**:
- Extends existing `AnalysisStage` enum pattern
- Used for state tracking and progress reporting

### ConfidenceLevel (Enum)

Three-tier confidence scoring for conclusions.

```
ConfidenceLevel:
  - HIGH: Verified with no contradictions
  - MEDIUM: Partial verification or mixed evidence
  - LOW: Unverified or contradicted
```

### Conclusion (Model)

A hypothesis formed during the Conclude stage.

```
Conclusion:
  conclusion_id: str (unique identifier)
  statement: str (the hypothesis text)
  supporting_evidence: list[str] (facts that support this)
  confidence: ConfidenceLevel
  verification_status: str ("pending" | "verified" | "contradicted" | "unverified")
  verification_queries: list[str] (queries used to verify)
  contradicting_evidence: list[str] (facts that contradict, if any)
```

**Validation Rules**:
- `statement` must be non-empty
- `confidence` defaults to `LOW` until verification
- `verification_status` defaults to `"pending"`

### VerificationResult (Model)

Result of verification search for a conclusion.

```
VerificationResult:
  conclusion_id: str (reference to Conclusion)
  query: str (the verification search query)
  confirming_facts: list[str]
  contradicting_facts: list[str]
  search_succeeded: bool
```

### PipelineState (Model)

Intermediate state passed between pipeline stages.

```
PipelineState:
  state_id: str (unique identifier for this run)
  original_proposal: ProductProposal
  user_idea: str | None (optional user direction)
  current_stage: PipelineStage
  completed_stages: list[PipelineStage]

  # Accumulated data
  research_results: list[WebSearchResult]
  analysis_themes: dict[str, list[str]] (category -> facts)
  conclusions: list[Conclusion]
  verification_results: list[VerificationResult]

  # Metadata
  created_at: datetime
  updated_at: datetime
  is_quick_mode: bool
  skipped_stages: list[PipelineStage]
```

**State Transitions**:
```
RESEARCH -> ANALYZE -> CONCLUDE -> VERIFY -> OUTPUT
            ↓ (quick)           ↓ (quick)
            skip ──────────────→ skip
```

**Validation Rules**:
- `completed_stages` must be subset of stages before `current_stage`
- `is_quick_mode` true implies `ANALYZE` and `VERIFY` in `skipped_stages`

### PipelineStateFile (Persistence Schema)

JSON schema for state persistence file (`refined-{id}.state.json`).

```json
{
  "schema_version": "1.0",
  "state_id": "string",
  "original_proposal_id": "string",
  "user_idea": "string | null",
  "current_stage": "RESEARCH | ANALYZE | CONCLUDE | VERIFY | OUTPUT",
  "completed_stages": ["RESEARCH", ...],
  "is_quick_mode": false,
  "skipped_stages": [],
  "data": {
    "research_results": [...],
    "analysis_themes": {...},
    "conclusions": [...],
    "verification_results": [...]
  },
  "metadata": {
    "created_at": "ISO8601",
    "updated_at": "ISO8601",
    "original_report_path": "string"
  }
}
```

## Extended Entities

### ProductProposal (Extended)

Add fields to existing model for enhanced refinement output.

```
ProductProposal (existing + new):
  # Existing fields...

  # New fields
  conclusions: list[Conclusion] | None
  evidence_confidence: ConfidenceLevel | None (overall confidence)
  idea_alignment_score: float | None (0.0-1.0, how well evidence supports user idea)
```

### RefinementResult (Extended)

Add pipeline metadata to existing model.

```
RefinementResult (existing + new):
  # Existing fields...

  # New fields
  pipeline_state_path: str | None (path to state file if saved)
  stages_completed: list[PipelineStage]
  stages_skipped: list[PipelineStage]
  was_resumed: bool (true if resumed from saved state)
  conclusions: list[Conclusion]
```

## Entity Relationships

```
ProductProposal (original)
       │
       ▼
PipelineState ────────────────────────────────────────┐
       │                                              │
       ├── research_results: list[WebSearchResult]    │
       │                                              │
       ├── analysis_themes: dict[str, list[str]]      │
       │                                              │
       ├── conclusions: list[Conclusion] ─────────────┤
       │         │                                    │
       │         └── verification_results ────────────┤
       │                                              │
       ▼                                              │
RefinementResult ─────────────────────────────────────┘
       │
       ▼
ProductProposal (refined)
```

## State Lifecycle

1. **Creation**: `PipelineState` created from `ProductProposal` + optional `user_idea`
2. **Research**: Populates `research_results`
3. **Analyze** (unless skipped): Populates `analysis_themes`
4. **Conclude**: Populates `conclusions` from themes or directly from research
5. **Verify** (unless skipped): Populates `verification_results`, updates conclusion confidence
6. **Output**: Generates refined `ProductProposal` with all accumulated data
7. **Persistence**: State saved to JSON after each stage (for resumption)

## Migration Notes

- New fields on `ProductProposal` are optional, backwards compatible
- New fields on `RefinementResult` are optional, backwards compatible
- New enums (`PipelineStage`, `ConfidenceLevel`) added to `models.py`
- New models (`Conclusion`, `VerificationResult`, `PipelineState`) added to `models.py`
