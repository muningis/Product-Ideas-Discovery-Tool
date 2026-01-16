# CLI Interface Contract: Proposal Refinement & Enhanced Output

**Feature**: 003-proposal-refinement
**Date**: 2026-01-16

## New Commands

### `product-ideas refine`

Refine an existing proposal with additional web search research.

```bash
product-ideas refine --from-report <path> --proposal <number> [OPTIONS]
```

**Arguments**:

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| `--from-report` | PATH | Yes | Path to existing report (md or json) |
| `--proposal` | INT | Yes | Proposal number to refine (1-indexed) |
| `--output` | PATH | No | Custom output path (default: auto-generated) |
| `--queries` | INT | No | Number of web search queries (default: 3, max: 5) |

**Examples**:

```bash
# Refine proposal #2 from a report
product-ideas refine --from-report output/report-2026-01-16_13-59-08.md --proposal 2

# Refine with custom output path
product-ideas refine --from-report output/report.md --proposal 1 --output my-refined-proposal.md

# Refine with more search queries
product-ideas refine --from-report output/report.md --proposal 3 --queries 5
```

**Output**:

```
Loading proposal #2 from report...
✓ Loaded: "TrustLearn Kids - Ethical educational entertainment"

Searching for market validation...
  → Query 1/3: "children educational apps ethical monetization market size"
  → Found 5 relevant sources
  → Query 2/3: "parent concerns kids app dark patterns advertising"
  → Found 8 relevant sources
  → Query 3/3: "premium educational apps subscription willingness to pay"
  → Found 4 relevant sources
✓ Web search complete: 17 sources gathered

Analyzing and refining proposal...
  → Extracting market data...
  → Validating problem statement...
  → Enhancing evidence section...
✓ Analysis complete

Writing refined proposal...
✓ Saved: output/refined-prop_abc123-2026-01-16_14-30-00.md

Refined proposal ready!
  Original: prop_abc123 (TrustLearn Kids)
  New evidence: 12 additional data points
  File: output/refined-prop_abc123-2026-01-16_14-30-00.md
```

**Exit Codes**:

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | General error |
| 2 | Configuration error (missing API key) |
| 3 | Report/proposal not found |
| 4 | Web search failed after retries |

---

## Modified Commands

### `product-ideas run` (Updated Output)

Enhanced progress display showing each source being analyzed.

**New Output Format**:

```
Starting analysis pipeline...

Scraping data sources...
⠋ Scraping Reddit...
  → r/SaaS: "How I validated my idea in 2 weeks"
  → r/startups: "Looking for co-founder feedback"
  → r/Entrepreneur: "My journey building a SaaS"
✓ Reddit: 156 posts scraped

⠋ Scraping HackerNews...
  → Show HN: "I built a tool to automate X"
  → Ask HN: "What tools do you wish existed?"
✓ HackerNews: 89 stories scraped

⠋ Scraping ProductHunt...
  → "AI Writing Assistant - Write better emails"
  → "DevTools Pro - Debug faster"
✓ ProductHunt: 45 products scraped

Analyzing content...
⠋ Stage 1/5: Summarizing...
  → Processing Reddit batch 1/4 (50 items)
  → Processing Reddit batch 2/4 (50 items)
  → Processing Reddit batch 3/4 (50 items)
  → Processing Reddit batch 4/4 (6 items)
✓ Summarize: 156 Reddit items → 23 themes identified

⠋ Stage 2/5: Cross-referencing...
  → Comparing Reddit ↔ HackerNews
  → Comparing Reddit ↔ ProductHunt
  → Comparing HackerNews ↔ ProductHunt
✓ Cross-reference: 15 common patterns found

⠋ Stage 3/5: Validating...
✓ Validate: 12 claims verified

⠋ Stage 4/5: Identifying gaps...
✓ Gaps: 5 market opportunities identified

⠋ Stage 5/5: Generating proposals...
  → Proposal 1: "TrustLearn Kids"
  → Proposal 2: "DataVault Suite"
  → Proposal 3: "SwiftTask"
✓ Proposals: 3 proposals generated

Report saved: output/report-2026-01-16_15-00-00.md
```

---

### `product-ideas generate` (Updated)

Ensure all generated proposals include required sections.

**Validation Added**:
- Validates template has all required placeholders before rendering
- Warns if any placeholder is not replaced
- Includes `{{hackathon_scope}}` and `{{success_criteria}}` in output

---

## Environment Variables

### New Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PERPLEXITY_API_KEY` | For refine | None | Perplexity API key for web search |

### Existing Variables (unchanged)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | Yes | None | Anthropic API key for AI analysis |

**Error Messages**:

```
# Missing Perplexity key when using refine
Error: PERPLEXITY_API_KEY environment variable is not set.
Set it with: export PERPLEXITY_API_KEY="your_key_here"
Get a key at: https://www.perplexity.ai/api-platform

# Missing Anthropic key
Error: ANTHROPIC_API_KEY environment variable is not set.
```

---

## Progress Callback Interface

For internal use by pipeline stages.

```python
from typing import Callable, Optional
from src.storage.models import ProgressEvent

# Callback type for progress updates
ProgressCallback = Callable[[ProgressEvent], None]

# Usage in pipeline
def run_pipeline(
    sources: list[Source],
    on_progress: Optional[ProgressCallback] = None,
) -> AnalysisResult:
    if on_progress:
        on_progress(ProgressEvent(
            source=Source.REDDIT,
            stage="scrape",
            status=ProgressStatus.STARTED,
            message="Scraping Reddit...",
            current=0,
            total=100,
        ))
    # ... scraping logic ...
    if on_progress:
        on_progress(ProgressEvent(
            source=Source.REDDIT,
            stage="scrape",
            status=ProgressStatus.IN_PROGRESS,
            message="Scraping Reddit...",
            item_title="How I validated my idea in 2 weeks",
            current=1,
            total=100,
        ))
```

---

## JSON Output Mode

All commands support `--json` flag for machine-readable output.

### `product-ideas refine --json`

```json
{
  "status": "success",
  "refinement": {
    "refinement_id": "ref_abc12345",
    "original_proposal_id": "prop_abc123",
    "output_path": "output/refined-prop_abc123-2026-01-16_14-30-00.md",
    "web_searches_performed": 3,
    "sources_found": 17,
    "new_evidence_count": 12
  }
}
```

### Error Response

```json
{
  "status": "error",
  "error": {
    "code": "PROPOSAL_NOT_FOUND",
    "message": "Proposal #5 not found in report. Report contains 3 proposals.",
    "details": {
      "report_path": "output/report.md",
      "requested_proposal": 5,
      "available_proposals": 3
    }
  }
}
```
