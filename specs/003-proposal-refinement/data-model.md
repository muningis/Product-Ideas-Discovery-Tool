# Data Model: Proposal Refinement & Enhanced Output

**Feature**: 003-proposal-refinement
**Date**: 2026-01-16

## Entity Changes

### New Entities

#### RefinementResult

Stores the result of a proposal refinement operation.

```python
class RefinementResult(BaseModel):
    """Result of a proposal refinement operation."""

    refinement_id: str                    # Unique ID: ref_{uuid8}
    original_proposal_id: str             # Reference to source proposal
    original_report_path: str             # Path to source report
    web_search_queries: list[str]         # Queries sent to Perplexity
    web_search_results: list[WebSearchResult]  # Structured search results
    enhanced_evidence: dict[str, list[str]]    # New evidence by category
    refined_proposal: ProductProposal     # The refined proposal
    created_at: datetime                  # Timestamp
    output_path: str                      # Path to output file
```

**Relationships**:
- References `ProductProposal` via `original_proposal_id`
- Contains a new `ProductProposal` in `refined_proposal`

**Validation Rules**:
- `original_proposal_id` must exist in source report
- `web_search_results` must have at least 1 result
- `output_path` must be writable

---

#### WebSearchResult

Structured result from Perplexity API call.

```python
class WebSearchResult(BaseModel):
    """Single web search result from Perplexity."""

    query: str                            # The search query
    response_text: str                    # Full response from API
    citations: list[str]                  # URLs cited in response
    extracted_facts: list[str]            # Key facts extracted
    relevance_score: float                # 0.0-1.0 relevance to proposal
    fetched_at: datetime                  # When search was performed
```

**Validation Rules**:
- `relevance_score` must be between 0.0 and 1.0
- `citations` should be valid URLs

---

#### ProgressEvent

Real-time progress update for CLI display.

```python
class ProgressEvent(BaseModel):
    """Progress event for real-time CLI updates."""

    source: Optional[Source]              # Data source (reddit, etc.) or None for stages
    stage: str                            # Current stage name
    status: ProgressStatus                # started, in_progress, completed, failed
    message: str                          # Human-readable message
    current: int = 0                      # Current item count
    total: int = 0                        # Total items expected
    item_title: Optional[str] = None      # Title of current item being processed
    timestamp: datetime                   # Event timestamp
```

---

### New Enums

```python
class ProgressStatus(str, Enum):
    """Progress event status values."""

    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisStage(str, Enum):
    """Pipeline analysis stages."""

    SUMMARIZE = "summarize"
    CROSS_REFERENCE = "cross_reference"
    VALIDATE = "validate"
    GAPS = "gaps"
    PROPOSAL = "proposal"
    REFINE = "refine"              # NEW: Refinement stage
```

---

### Modified Entities

#### ProductProposal (Extended)

Add new fields for refined proposals and updated template sections.

```python
class ProductProposal(BaseModel):
    """Generated product proposal."""

    proposal_id: str
    gap_id: str
    problem_statement: str                 # Maps to {{problem}}
    solution_approach: str                 # Maps to {{solution}}
    target_audience: dict[str, str]        # Maps to {{target_audience}}
    hackathon_scope: str                   # NEW: Maps to {{hackathon_scope}}
    success_criteria: list[str]            # NEW: Maps to {{success_criteria}}
    evidence_refs: list[str]
    template_content: str

    # Refinement-specific fields (optional)
    original_proposal_id: Optional[str] = None    # Set for refined proposals
    is_refined: bool = False                      # True if this is a refinement
    web_search_evidence: list[str] = Field(default_factory=list)  # From Perplexity
```

---

#### AnalysisCache (Extended)

Add refinement stage support.

```python
class AnalysisCache(BaseModel):
    """Cached AI analysis response."""

    id: Optional[int] = None
    stage: AnalysisStage                  # Now includes REFINE
    input_hash: str
    output: dict[str, Any]
    model_used: Optional[str] = None
    tokens_used: Optional[int] = None
    created_at: datetime
```

---

## State Transitions

### Refinement Workflow States

```
┌─────────────┐
│   IDLE      │
└──────┬──────┘
       │ refine command
       ▼
┌─────────────┐
│  LOADING    │ Load proposal from report
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ SEARCHING   │ Web search via Perplexity (with retries)
└──────┬──────┘
       │ max 3 retries
       ▼
┌─────────────┐
│ ANALYZING   │ AI analysis of search results
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ GENERATING  │ Generate refined proposal
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  COMPLETED  │ Write output file
└─────────────┘
```

**Failure States**:
- LOADING → FAILED: Report/proposal not found
- SEARCHING → FAILED: API failures after 3 retries
- ANALYZING → FAILED: AI processing error
- GENERATING → FAILED: Template rendering error

---

## Template Variable Mapping

| Template Variable | Model Field | Required |
|-------------------|-------------|----------|
| `{{product_name}}` | `proposal_data["product_name"]` | Yes |
| `{{tagline}}` | `proposal_data["tagline"]` | Yes |
| `{{problem}}` | `problem_statement` | Yes |
| `{{solution}}` | `solution_approach` | Yes |
| `{{target_audience}}` | `target_audience` (formatted) | Yes |
| `{{hackathon_scope}}` | `hackathon_scope` | Yes |
| `{{success_criteria}}` | `success_criteria` (formatted list) | Yes |
| `{{features}}` | `proposal_data["key_features"]` (formatted) | Yes |
| `{{evidence}}` | `evidence_refs` + `web_search_evidence` | Yes |
| `{{risks}}` | `proposal_data["risks"]` (formatted) | Yes |
| `{{next_steps}}` | `proposal_data["next_steps"]` (formatted) | Yes |
| `{{confidence_score}}` | `proposal_data["confidence_score"]` | Yes |
| `{{original_proposal_id}}` | `original_proposal_id` | Conditional |

---

## Storage Schema Updates

No database schema changes required. All new entities are in-memory only (following existing pattern for `MarketGap` and `ProductProposal`).

Output files:
- Refined proposals: `output/refined-{original_id}-{timestamp}.md`
- JSON sidecar: `output/refined-{original_id}-{timestamp}.json`
