# CLI Interface Contract: Enhanced Refinement

**Feature**: 004-enhanced-refinement-workflow
**Date**: 2026-01-16

## Command: `product-ideas refine`

### Synopsis

```bash
product-ideas refine --from-report <PATH> --proposal <N> [OPTIONS]
```

### Options

| Option | Type | Required | Default | Description |
|--------|------|----------|---------|-------------|
| `--from-report` | PATH | Yes | - | Path to existing report (markdown or JSON) |
| `--proposal` | INT | Yes | - | 1-indexed proposal number to refine |
| `--idea` | TEXT | No | None | User's specific product idea direction |
| `--output` | PATH | No | Auto | Output path for refined proposal |
| `--queries` | INT | No | 3 | Number of research queries (1-5) |
| `--quick` | FLAG | No | False | Skip Analyze and Verify stages |
| `--resume` | PATH | No | None | Resume from saved state file |
| `--verbose` | FLAG | No | False | Show detailed intermediate results |
| `--json` | FLAG | No | False | Output result as JSON |

### New Options (this feature)

#### `--idea <TEXT>`

Provide a specific product idea direction for refinement.

**Behavior**:
- Idea text is incorporated into research queries
- Conclusions are evaluated for alignment with idea
- Output highlights evidence supporting/contradicting idea

**Example**:
```bash
product-ideas refine \
  --from-report output/report.md \
  --proposal 1 \
  --idea "A mobile app that uses AI to track mood patterns"
```

**Validation**:
- Must be non-empty string if provided
- Maximum 500 characters

#### `--quick`

Enable quick mode, skipping Analyze and Verify stages.

**Behavior**:
- Executes: Research → Conclude → Output
- Skips: Analyze, Verify
- Faster execution, less thorough validation
- Conclusions have `LOW` confidence by default

**Example**:
```bash
product-ideas refine \
  --from-report output/report.md \
  --proposal 1 \
  --quick
```

#### `--resume <PATH>`

Resume a previously interrupted refinement from saved state.

**Behavior**:
- Loads state from specified JSON file
- Continues from last completed stage
- Validates state file schema version

**Example**:
```bash
product-ideas refine --resume output/refined-prop_001.state.json
```

**Validation**:
- File must exist
- Schema version must be compatible
- Original report must still be accessible

### Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | General error |
| 2 | Configuration error (missing API key, invalid config) |
| 3 | Input error (report not found, invalid proposal number) |
| 4 | Pipeline error (stage failure, API error) |
| 5 | Resume error (invalid state file, incompatible version) |

### Output Formats

#### Standard Output (default)

```
[Research] Gathering market data...
  → Query 1/3: "AI mood tracking market size 2025"
  → Query 2/3: "mental health app user needs"
  → Query 3/3: "mood tracking app competitors"
  ✓ Found 12 relevant facts

[Analyze] Identifying patterns...
  → Extracting themes from 12 facts
  ✓ Identified 4 themes: market_growth, user_needs, competition, trends

[Conclude] Forming hypotheses...
  → Conclusion 1: Market growing 35% annually (HIGH confidence)
  → Conclusion 2: Users want privacy-focused solutions (MEDIUM confidence)
  ✓ Formed 3 conclusions

[Verify] Validating conclusions...
  → Verifying: "Market growing 35% annually"
    ✓ Confirmed by 2 sources
  → Verifying: "Users want privacy-focused solutions"
    ⚠ Mixed evidence (1 confirming, 1 contradicting)
  ✓ Verified 2/3 conclusions

[Output] Generating refined proposal...
  ✓ Refined proposal saved to: output/refined-prop_001-2026-01-16_14-30-00.md

Summary:
  Stages: 5/5 completed
  Conclusions: 3 (1 HIGH, 1 MEDIUM, 1 LOW)
  Evidence gathered: 18 facts
  Time elapsed: 45 seconds
```

#### Verbose Output (`--verbose`)

Adds intermediate results after each stage:

```
[Research] Gathering market data...
  ...
  ✓ Found 12 relevant facts

  Research Results:
  - "Global mental health app market valued at $5.2B in 2024"
  - "Mood tracking apps see 40% higher retention than generic wellness apps"
  ...

[Analyze] Identifying patterns...
  ...
  ✓ Identified 4 themes

  Analysis Themes:
  market_growth:
    - "Market valued at $5.2B"
    - "Growing 35% annually"
  user_needs:
    - "Privacy concerns are top barrier"
    ...
```

#### JSON Output (`--json`)

```json
{
  "success": true,
  "refinement_id": "ref_abc12345",
  "original_proposal_id": "prop_001",
  "stages_completed": ["RESEARCH", "ANALYZE", "CONCLUDE", "VERIFY", "OUTPUT"],
  "stages_skipped": [],
  "was_resumed": false,
  "conclusions": [
    {
      "conclusion_id": "conc_001",
      "statement": "Market growing 35% annually",
      "confidence": "HIGH",
      "verification_status": "verified"
    }
  ],
  "output_path": "output/refined-prop_001-2026-01-16_14-30-00.md",
  "state_path": "output/refined-prop_001.state.json",
  "elapsed_seconds": 45
}
```

### Progress Events

Progress callbacks emit `ProgressEvent` with stage information:

```python
ProgressEvent(
    source=None,  # Not source-specific
    stage="RESEARCH",  # Current pipeline stage
    status=ProgressStatus.IN_PROGRESS,
    message="Query 1/3: AI mood tracking market size",
    current=1,
    total=3,
    item_title="AI mood tracking market size 2025"
)
```

### Error Handling

#### Missing Report
```
Error: Report not found: output/missing-report.md
Hint: Run 'product-ideas run' first to generate a report with proposals.
```

#### Invalid Proposal Number
```
Error: Proposal #5 not found. Report contains 3 proposals.
Hint: Use --proposal with a number between 1 and 3.
```

#### Missing API Key
```
Error: PERPLEXITY_API_KEY environment variable not set.
Hint: Export your Perplexity API key to enable web search.
```

#### Rate Limit
```
Warning: Rate limit reached. Waiting 30 seconds...
[Paused] State saved to: output/refined-prop_001.state.json
         Resume with: product-ideas refine --resume output/refined-prop_001.state.json
```

#### Stage Failure
```
Error: Verify stage failed after 3 retries.
[Partial] State saved to: output/refined-prop_001.state.json
          Resume with: product-ideas refine --resume output/refined-prop_001.state.json
          Or skip verification with: product-ideas refine --from-report ... --quick
```

### Backwards Compatibility

All existing `refine` command behavior preserved:

```bash
# These continue to work exactly as before:
product-ideas refine --from-report output/report.md --proposal 1
product-ideas refine --from-report output/report.md --proposal 1 --queries 5
product-ideas refine --from-report output/report.md --proposal 1 --output my-refined.md
```

New options (`--idea`, `--quick`, `--resume`) are additive and optional.
