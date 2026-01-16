# Quickstart: Product Idea Discovery Tool

Get up and running with the Product Idea Discovery Tool in under 5 minutes.

## Prerequisites

- Python 3.11 or higher
- An Anthropic API key ([get one here](https://console.anthropic.com/))
- (Optional) X/Twitter account for Twitter scraping

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd product-idea-discovery

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .

# Install Playwright browsers (for ProductHunt fallback)
playwright install chromium
```

## Configuration

### 1. Set Required Environment Variables

```bash
# Required: Anthropic API key
export ANTHROPIC_API_KEY="sk-ant-..."

# Optional: Twitter credentials (for Twitter/X scraping)
export TWITTER_USERNAME="your_username"
export TWITTER_PASSWORD="your_password"
```

### 2. Create Configuration File (Optional)

Create `~/.product-ideas/config.yaml` or `./config.yaml`:

```yaml
scraping:
  days_back: 90
  rate_limit_seconds: 2

  reddit:
    subreddits:
      - SideProject
      - startups
      - AppIdeas
      - productivity

  hackernews:
    min_points: 5

analysis:
  model: claude-sonnet-4-20250514
  batch_size: 30

output:
  directory: ./output
```

## Quick Start

### Run the Full Pipeline

```bash
# Scrape all sources, analyze, and generate proposals
product-ideas run

# Customize time range and sources
product-ideas run --days 60 --sources ph,reddit,hn
```

### Step-by-Step Execution

```bash
# Step 1: Scrape data from sources
product-ideas scrape --sources all --days 90

# Step 2: Analyze scraped data
product-ideas analyze

# Step 3: Generate proposals
product-ideas generate --top-n 3

# Check status at any time
product-ideas status
```

## Example Session

```bash
$ product-ideas run --days 30 --sources reddit,hn

Product Idea Discovery Tool v1.0.0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[1/4] Scraping sources...
  ✓ Reddit: 156 items
  ✓ HackerNews: 98 items

[2/4] Analyzing data...
  ✓ Summarization complete
  ✓ Cross-reference complete
  ✓ Validation complete

[3/4] Identifying market gaps...
  ✓ Found 4 gaps (2 high-confidence)

[4/4] Generating proposals...
  ✓ Generated 3 proposals

Report saved to: output/report-2026-01-16.md
```

## Output

The tool generates a markdown report at `output/report-{date}.md` containing:

1. **Executive Summary** - Key findings and top opportunity
2. **Market Landscape** - Recent product launches and user sentiment
3. **Identified Market Gaps** - Opportunities with evidence from each source
4. **Product Proposals** - Detailed proposals for top gaps

## Common Commands

| Command | Description |
|---------|-------------|
| `product-ideas run` | Full pipeline execution |
| `product-ideas scrape` | Scrape data only |
| `product-ideas analyze` | Analyze existing data |
| `product-ideas generate` | Generate proposals |
| `product-ideas status` | Show database status |
| `product-ideas cache clear` | Clear analysis cache |
| `product-ideas export --format json` | Export data |

## Troubleshooting

### "ANTHROPIC_API_KEY not set"

Set the environment variable:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### "Insufficient sources: 1/2 required"

At least 2 sources must succeed for analysis. Check:
- Network connectivity
- Rate limits (wait and retry)
- Twitter credentials if using Twitter source

### "Rate limit exceeded"

Wait a few minutes and retry. Adjust rate limits in config:
```yaml
scraping:
  rate_limit_seconds: 5  # Increase delay between requests
```

### Slow Scraping

For faster runs:
```bash
# Skip sources you don't need
product-ideas run --sources reddit,hn

# Use cached data
product-ideas run --skip-scrape
```

## Next Steps

1. **Customize subreddits**: Edit config to target your niche
2. **Create custom templates**: Add your own proposal template
3. **Schedule runs**: Set up a cron job for regular discovery
4. **Export data**: Use `product-ideas export` for further analysis

## Getting Help

```bash
# Show all commands
product-ideas --help

# Show help for specific command
product-ideas run --help
product-ideas scrape --help
```
