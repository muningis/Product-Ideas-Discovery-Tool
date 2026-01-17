# Quickstart: Perplexity Discovery Integration

**Feature**: 005-perplexity-discovery
**Date**: 2026-01-16

## Prerequisites

1. Existing product-ideas CLI installed and working
2. Perplexity API key from https://www.perplexity.ai/api-platform

## Setup

### 1. Set Environment Variable

```bash
export PERPLEXITY_API_KEY="pplx-..."
```

Or add to your `.env` file:

```
PERPLEXITY_API_KEY=pplx-...
```

### 2. Verify Configuration (Optional)

Check that Perplexity is detected:

```bash
product-ideas status
```

Expected output includes:

```
Scraped Data:
  producthunt       123 items (last: 2026-01-15)
  reddit            456 items (last: 2026-01-15)
  ...
  perplexity          0 items (last: never)    # Shows if API key detected

API Usage:
  Perplexity:  0 queries
  Claude:      150 calls, 45,230 tokens
```

## Usage

### Basic: Run Perplexity Only

```bash
product-ideas scrape --sources perplexity
```

### Combined: All Sources Including Perplexity

```bash
product-ideas scrape --sources all
```

When `PERPLEXITY_API_KEY` is set, Perplexity is automatically included in "all".

### With Focus Context

```bash
product-ideas scrape --sources perplexity --focus "productivity apps for remote teams"
```

Or use a preset:

```bash
product-ideas scrape --sources perplexity --focus-preset dev-tools
```

### Control Query Count

Set query count via `config.yaml`:

```yaml
scraping:
  perplexity:
    queries_per_run: 3
```

### Custom Query Templates

In `config.yaml`:

```yaml
scraping:
  perplexity:
    queries_per_run: 4
    query_templates:
      - "{focus} market size and growth 2024"
      - "biggest challenges in {focus}"
      - "startups disrupting {focus}"
      - "{focus} user demographics and behavior"
```

## Full Discovery Pipeline

```bash
# Scrape all sources (including Perplexity if key is set)
product-ideas run --sources all --days 90 --focus "developer tools"
```

This will:
1. Scrape ProductHunt, Reddit, Twitter, HackerNews
2. Query Perplexity for market research (if API key set)
3. Analyze all data together
4. Generate market gap analysis and proposals

## Checking API Usage

```bash
product-ideas status
```

Shows cumulative API usage:

```
API Usage:
  Perplexity:  25 queries
  Claude:      150 calls, 45,230 tokens
```

## Troubleshooting

### "PERPLEXITY_API_KEY not set" Error

```bash
# Verify the key is exported
echo $PERPLEXITY_API_KEY

# Should show: pplx-...
```

### Perplexity Not Appearing in "all" Sources

Check if the key is valid:

```bash
product-ideas scrape --sources perplexity
```

If this fails with an API error, verify your key at https://www.perplexity.ai/api-platform

### Rate Limiting

Perplexity has rate limits. The scraper automatically retries with exponential backoff. If queries consistently fail:

1. Reduce `queries_per_run` in config
2. Wait a few minutes and retry
3. Check your Perplexity plan limits

## Configuration Reference

```yaml
# config.yaml
scraping:
  perplexity:
    # Number of search queries per run (1-10)
    queries_per_run: 5

    # Custom query templates (optional)
    # Must include {focus} placeholder
    query_templates:
      - "{focus} market trends"
      - "problems with {focus}"
      - "{focus} competitors"

    # Disable even if API key is set (optional)
    enabled: true
```
