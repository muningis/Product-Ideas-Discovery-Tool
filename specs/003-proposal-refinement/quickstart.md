# Quickstart: Proposal Refinement & Enhanced Output

**Feature**: 003-proposal-refinement
**Date**: 2026-01-16

## Prerequisites

1. Existing `product-ideas` installation
2. Anthropic API key (existing)
3. Perplexity API key (new - for refinement feature)

## Setup

### 1. Get Perplexity API Key

1. Go to https://www.perplexity.ai/api-platform
2. Create an account or sign in
3. Generate an API key
4. Set the environment variable:

```bash
export PERPLEXITY_API_KEY="pplx-xxxxxxxxxxxxxxxx"
```

Add to your shell profile (`~/.bashrc`, `~/.zshrc`) for persistence.

### 2. Install New Dependency

```bash
pip install perplexityai
```

Or reinstall the package:

```bash
pip install -e ".[dev]"
```

## Usage

### Refine an Existing Proposal

```bash
# First, generate a report if you don't have one
product-ideas run --sources reddit,hackernews

# List proposals in a report
product-ideas status --report output/report-2026-01-16_13-59-08.md

# Refine proposal #2 with web search
product-ideas refine \
  --from-report output/report-2026-01-16_13-59-08.md \
  --proposal 2
```

### View Enhanced Progress

The `run` command now shows per-source progress:

```bash
product-ideas run --sources reddit,hackernews,producthunt
```

You'll see output like:

```
⠋ Scraping Reddit...
  → r/SaaS: "How I validated my idea"
  → r/startups: "Looking for feedback"
✓ Reddit: 156 posts scraped
```

### Run Tests with Mock AI

Tests automatically use mock AI (no API calls):

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html
```

## Template Variables

When creating custom templates, use these variables:

| Variable | Description |
|----------|-------------|
| `{{product_name}}` | Product name |
| `{{tagline}}` | One-line description |
| `{{problem}}` | Problem definition |
| `{{solution}}` | Proposed solution |
| `{{target_audience}}` | Target user description |
| `{{hackathon_scope}}` | MVP/hackathon scope |
| `{{success_criteria}}` | Success metrics |
| `{{features}}` | Key features list |
| `{{evidence}}` | Market evidence |
| `{{risks}}` | Risks and challenges |
| `{{next_steps}}` | Recommended actions |
| `{{confidence_score}}` | Analysis confidence |
| `{{original_proposal_id}}` | Original ID (refined only) |

## Verify Installation

```bash
# Check version
product-ideas version

# Verify Perplexity key is set
echo $PERPLEXITY_API_KEY

# Test refinement (requires existing report)
product-ideas refine --help
```

## Troubleshooting

### "PERPLEXITY_API_KEY is not set"

```bash
export PERPLEXITY_API_KEY="your_key_here"
```

### "Proposal #X not found in report"

Check available proposals:
```bash
product-ideas status --report output/your-report.md
```

### "Web search failed after retries"

- Check your internet connection
- Verify Perplexity API key is valid
- Check Perplexity API status at https://status.perplexity.ai

### Tests consuming API tokens

Ensure you're running with pytest fixtures:
```bash
pytest tests/  # Uses mock AI automatically
```

Do NOT run tests with:
```bash
python -m src.cli run  # This uses real API
```
