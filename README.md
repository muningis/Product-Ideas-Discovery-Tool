# Product Ideas Discovery Tool

A CLI tool to discover product ideas by analyzing market gaps from ProductHunt, Reddit, Twitter/X, and HackerNews.

## Features

- **Multi-source scraping**: Collect data from ProductHunt, Reddit, Twitter/X, and HackerNews
- **AI-powered analysis**: 5-stage analysis pipeline using Claude to identify market gaps
- **Evidence-based proposals**: Generate product proposals backed by real user feedback
- **Local-first storage**: SQLite database with intelligent caching
- **Customizable templates**: Define your own proposal format

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd product-ideas

# Install with pip
pip install -e .

# Or with dev dependencies
pip install -e ".[dev]"

# Install Playwright browsers (for ProductHunt scraping)
playwright install chromium
```

## Configuration

### Environment Variables

Required:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

Optional (for Twitter/X scraping):
```bash
export TWITTER_USERNAME=your_username
export TWITTER_PASSWORD=your_password
```

### Configuration File

Create `~/.product-ideas/config.yaml` or `./config.yaml`:

```yaml
scraping:
  default_days: 90
  rate_limit_delay: 1.0
  max_retries: 3
  reddit:
    enabled: true
    subreddits:
      - "SaaS"
      - "startups"
      - "Entrepreneur"
  hackernews:
    enabled: true
    categories:
      - "Show HN"
      - "Ask HN"
  producthunt:
    enabled: true
  twitter:
    enabled: false

analysis:
  model: claude-sonnet-4-20250514
  max_tokens: 4096
  temperature: 0.7
  batch_size: 50
  # Focus configuration (optional)
  focus_preset: dev-tools  # Use a built-in preset
  # Or use a custom focus description:
  # focus: "Focus on mobile apps for pet owners"
  # Define custom presets:
  presets:
    pet-apps:
      description: "Apps for pet owners"
      focus_context: "Focus on mobile apps for pet care, vet appointments, and pet communities"

output:
  output_dir: reports
  template_path: templates/proposal.md

database_path: ~/.product-ideas/data.db
```

## Usage

### Full Pipeline

Run the complete pipeline (scrape → analyze → generate report):

```bash
product-ideas run
```

With options:
```bash
product-ideas run \
  --sources reddit,hackernews \
  --days 60 \
  --top-n 5 \
  --output my-report.md

# With custom focus
product-ideas run --focus "Focus on apps for remote workers"

# With a built-in preset
product-ideas run --focus-preset consumer-lifestyle
```

### Custom Discovery Focus

Control what types of product ideas the tool discovers:

```bash
# List available presets
product-ideas presets

# Use a built-in preset
product-ideas run --focus-preset consumer-lifestyle
product-ideas run --focus-preset group-coordination
product-ideas run --focus-preset everyday-problems

# Use a custom focus description
product-ideas run --focus "Focus on tools for freelance designers"
```

Built-in presets:
- `dev-tools`: Developer tools, APIs, SDKs, CLI tools, libraries (default)
- `consumer-lifestyle`: Mobile/web apps for entertainment, hobbies, fitness
- `group-coordination`: Tools for teams, families, friends coordinating activities
- `everyday-problems`: Apps solving household, organization, budgeting challenges

### Individual Commands

#### Scraping

```bash
# Scrape all sources
product-ideas scrape

# Scrape specific sources
product-ideas scrape --sources reddit,hackernews

# Limit results and time range
product-ideas scrape --sources reddit --days 30 --limit 100
```

#### Analysis

```bash
# Run analysis on existing data
product-ideas analyze

# Run specific pipeline stage
product-ideas analyze --stage summarize
product-ideas analyze --stage gaps
```

#### Generate Proposals

```bash
# Generate proposals from existing analysis
product-ideas generate --top-n 5

# Use custom template
product-ideas generate --template my-template.md

# Generate proposal for a specific gap from an existing report
product-ideas generate --from-report output/report-2026-01-16_13-21-02.md --gap 5

# Generate proposals for multiple specific gaps
product-ideas generate --from-report output/report-2026-01-16_13-21-02.md --gap 1,3,5
```

#### Utilities

```bash
# Check status
product-ideas status

# Export data
product-ideas export --format json --output export.json
product-ideas export --format csv --sources reddit

# Manage cache
product-ideas cache stats
product-ideas cache clear
product-ideas cache clear --stage summarize

# Version
product-ideas version
```

### Global Options

```bash
# JSON output for all commands
product-ideas --json status

# Quiet mode (errors only)
product-ideas --quiet run

# Verbose mode
product-ideas --verbose scrape

# Custom config file
product-ideas --config /path/to/config.yaml run
```

## Analysis Pipeline

The tool uses a 5-stage AI analysis pipeline:

1. **Summarize**: Extract themes, pain points, and feature requests from each source
2. **Cross-Reference**: Find common patterns across multiple sources
3. **Validate**: Verify findings against original evidence
4. **Gap Analysis**: Identify market gaps with demand signals
5. **Proposal Generation**: Generate actionable product proposals

### Minimum Source Requirement

Analysis requires data from at least 2 different sources to ensure diverse perspectives and cross-validation.

## Output

### Report Structure

The generated markdown report includes:

1. **Executive Summary**: Key findings and top opportunities
2. **Market Landscape**: Sources analyzed with statistics
3. **Identified Market Gaps**: Detailed gaps with evidence and demand signals
4. **Product Proposals**: Actionable proposals with problem statements and solution approaches

### Custom Templates

Create a custom proposal template with these placeholders:

```markdown
# {{product_name}}

> {{tagline}}

## Problem
{{problem}}

## Solution
{{solution}}

## Features
{{features}}

## Target Audience
{{target_audience}}

## Competition
{{competitive_landscape}}

## Evidence
{{evidence}}

## Risks
{{risks}}

## Next Steps
{{next_steps}}

*Confidence: {{confidence_score}}*
```

## Development

### Setup

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html
```

### Project Structure

```
product-ideas/
├── src/
│   ├── __init__.py
│   ├── cli.py              # Typer CLI commands
│   ├── config.py           # Configuration handling
│   ├── storage/
│   │   ├── models.py       # Pydantic models
│   │   └── database.py     # SQLite operations
│   ├── scrapers/
│   │   ├── base.py         # Abstract base scraper
│   │   ├── producthunt.py
│   │   ├── reddit.py
│   │   ├── twitter.py
│   │   └── hackernews.py
│   ├── ai/
│   │   ├── client.py       # Anthropic API client
│   │   └── prompts.py      # Prompt templates
│   ├── analysis/
│   │   ├── pipeline.py     # Pipeline orchestrator
│   │   ├── summarizer.py   # Stage 1
│   │   ├── cross_reference.py  # Stage 2
│   │   ├── validator.py    # Stage 3
│   │   ├── gap_analyzer.py # Stage 4
│   │   └── proposal_generator.py  # Stage 5
│   └── output/
│       └── renderer.py     # Markdown report generation
├── templates/
│   └── proposal.md         # Default proposal template
├── tests/
│   ├── unit/
│   └── integration/
├── pyproject.toml
└── README.md
```

## Exit Codes

| Code | Description |
|------|-------------|
| 0    | Success |
| 1    | General error |
| 2    | Configuration error |
| 3    | Scraping error |
| 4    | Analysis error |

## License

MIT
