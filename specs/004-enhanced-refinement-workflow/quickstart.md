# Quickstart: Enhanced Refinement Workflow

**Feature**: 004-enhanced-refinement-workflow
**Date**: 2026-01-16

## Prerequisites

1. **Existing installation**: `product-ideas` CLI installed
2. **API Key**: `PERPLEXITY_API_KEY` environment variable set
3. **Existing report**: At least one report with proposals generated

## Basic Usage

### Refine with your own idea direction

```bash
# Refine proposal #1 with a specific product idea
product-ideas refine \
  --from-report output/report-2026-01-16.md \
  --proposal 1 \
  --idea "A mobile app that uses AI to track mood patterns"
```

Output will incorporate your idea direction while validating it against market evidence.

### Quick refinement (faster, less thorough)

```bash
# Skip Analyze and Verify stages for faster results
product-ideas refine \
  --from-report output/report-2026-01-16.md \
  --proposal 1 \
  --quick
```

### Verbose mode (see all intermediate results)

```bash
product-ideas refine \
  --from-report output/report-2026-01-16.md \
  --proposal 1 \
  --verbose
```

### Resume interrupted refinement

```bash
# If refinement was interrupted, resume from saved state
product-ideas refine --resume output/refined-prop_001.state.json
```

## Pipeline Stages

The enhanced refinement runs 5 stages:

1. **Research**: Gather market data via web search
2. **Analyze**: Identify patterns and themes (skipped in quick mode)
3. **Conclude**: Form hypotheses with confidence levels
4. **Verify**: Validate conclusions with targeted searches (skipped in quick mode)
5. **Output**: Generate refined proposal

## Output Files

After refinement, you'll find:

```
output/
├── refined-prop_001-2026-01-16_14-30-00.md    # Refined proposal
├── refined-prop_001-2026-01-16_14-30-00.json  # Proposal data
└── refined-prop_001.state.json                 # Pipeline state (for resumption)
```

## Confidence Levels

Conclusions are tagged with confidence:

- **HIGH**: Verified by multiple sources, no contradictions
- **MEDIUM**: Partial verification or mixed evidence
- **LOW**: Unverified or contradicted

## Common Workflows

### Explore multiple idea directions

```bash
# Try different ideas for the same proposal
product-ideas refine --from-report report.md --proposal 1 \
  --idea "B2B SaaS for enterprise teams"

product-ideas refine --from-report report.md --proposal 1 \
  --idea "Consumer mobile app for individuals"
```

### Iterate quickly, then validate

```bash
# Quick iteration first
product-ideas refine --from-report report.md --proposal 1 --quick

# Full validation when you find a promising direction
product-ideas refine --from-report report.md --proposal 1 \
  --idea "Your refined idea from quick exploration"
```

## Troubleshooting

### "PERPLEXITY_API_KEY not set"

```bash
export PERPLEXITY_API_KEY=your_api_key_here
```

### "Proposal #N not found"

Check how many proposals exist in your report:
```bash
product-ideas status --show-proposals output/report.md
```

### Rate limit errors

The pipeline auto-saves state. Resume when rate limit resets:
```bash
product-ideas refine --resume output/refined-prop_001.state.json
```
