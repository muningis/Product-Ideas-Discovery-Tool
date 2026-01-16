# CLI Interface Contract: Custom Discovery Focus

**Feature**: 002-custom-discovery-focus
**Date**: 2026-01-16

## New CLI Options

### Global Options (added to relevant commands)

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--focus` | string | None | Custom focus description to use for this run |
| `--focus-preset` | string | None | Name of preset to use (built-in or user-defined) |

**Mutual Exclusivity**: `--focus` and `--focus-preset` cannot be used together. If both provided, exit with error code 2.

## Command Modifications

### `product-ideas run`

```bash
product-ideas run [OPTIONS]

Options:
  --sources, -s TEXT        Sources to use (comma-separated)
  --days, -d INTEGER        Days of data to consider [default: 90]
  --template, -t TEXT       Path to custom proposal template
  --output, -o TEXT         Output file path
  --top-n, -n INTEGER       Number of proposals to generate [default: 3]
  --skip-scrape             Skip scraping, use existing data
  --no-cache                Disable cache for this run
  --focus TEXT              Custom focus description for analysis  # NEW
  --focus-preset TEXT       Preset focus category to use           # NEW
```

**Behavior**:
- Displays active focus at start: `Using focus: {focus_description[:50]}...`
- Focus is passed through entire analysis pipeline
- Focus is stored in database with run metadata

### `product-ideas analyze`

```bash
product-ideas analyze [OPTIONS]

Options:
  --sources, -s TEXT        Sources to analyze (comma-separated)
  --no-cache                Disable cache for this run
  --stage TEXT              Run specific stage only
  --focus TEXT              Custom focus description for analysis  # NEW
  --focus-preset TEXT       Preset focus category to use           # NEW
```

### `product-ideas generate`

```bash
product-ideas generate [OPTIONS]

Options:
  --template, -t TEXT       Path to custom proposal template
  --top-n, -n INTEGER       Number of proposals to generate [default: 3]
  --output, -o TEXT         Output file path
  --no-cache                Disable cache
  --focus TEXT              Custom focus description for analysis  # NEW
  --focus-preset TEXT       Preset focus category to use           # NEW
```

### `product-ideas status`

```bash
product-ideas status

# Output includes:
# ...
# Active Focus: consumer-lifestyle (preset)
# or
# Active Focus: "Custom focus about mobile apps..." (custom)
# or
# Active Focus: dev-tools (default)
```

### `product-ideas presets` (NEW COMMAND)

```bash
product-ideas presets [OPTIONS]

Options:
  --json                    Output in JSON format

# Default output (table):
┌──────────────────────┬────────────────────────────────────────┬──────────┐
│ Name                 │ Description                            │ Source   │
├──────────────────────┼────────────────────────────────────────┼──────────┤
│ dev-tools            │ Developer tools and technical products │ built-in │
│ consumer-lifestyle   │ Mobile/web apps for daily life         │ built-in │
│ group-coordination   │ Tools for group activities             │ built-in │
│ everyday-problems    │ Apps solving daily challenges          │ built-in │
│ pet-apps             │ Apps for pet owners                    │ config   │
└──────────────────────┴────────────────────────────────────────┴──────────┘

# JSON output:
{
  "presets": [
    {
      "name": "dev-tools",
      "description": "Developer tools and technical products",
      "source": "built-in"
    },
    ...
  ]
}
```

## Error Handling

### Error: Mutual Exclusivity Violation

```bash
$ product-ideas run --focus "custom" --focus-preset dev-tools
Error: --focus and --focus-preset are mutually exclusive. Use one or the other.
Exit code: 2
```

### Error: Invalid Preset Name

```bash
$ product-ideas run --focus-preset invalid-name
Error: Unknown preset 'invalid-name'. Available presets:
  - dev-tools (built-in)
  - consumer-lifestyle (built-in)
  - group-coordination (built-in)
  - everyday-problems (built-in)
Exit code: 2
```

### Error: User Preset Conflicts with Built-in

Occurs at config load time:

```bash
$ product-ideas run
Error: User-defined preset 'dev-tools' conflicts with built-in preset.
Please rename your custom preset in config.yaml.
Exit code: 2
```

### Warning: Empty Focus Description

```bash
$ product-ideas run --focus "   "
Warning: Empty focus description provided. Using default 'dev-tools' preset.
# Continues with default focus
```

### Warning: Focus Truncated

```bash
$ product-ideas run --focus "[very long text > 1000 chars]"
Warning: Focus description truncated to 1000 characters.
# Continues with truncated focus
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Configuration error (including focus/preset issues) |
| 3 | Scraping failure |
| 4 | Analysis/pipeline error |

## JSON Output Format

When `--json` flag is used, focus information is included:

```json
{
  "run_id": "abc-123",
  "status": "completed",
  "focus": {
    "description": "Focus on mobile apps for...",
    "source": "cli",  // "cli" | "config" | "preset" | "default"
    "preset_name": null  // or preset name if from preset
  },
  "gaps_found": 5,
  "proposals_generated": 3
}
```
