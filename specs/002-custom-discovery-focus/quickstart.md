# Quickstart: Custom Discovery Focus

**Feature**: 002-custom-discovery-focus
**Date**: 2026-01-16

## Overview

This feature allows you to configure what types of product ideas the tool discovers. Instead of only finding developer tools, you can now target consumer apps, group coordination tools, everyday problem solvers, and more.

## Quick Examples

### Use a Built-in Preset

```bash
# Discover consumer lifestyle apps
product-ideas run --focus-preset consumer-lifestyle

# Discover tools for group activities
product-ideas run --focus-preset group-coordination

# Discover everyday problem solving apps
product-ideas run --focus-preset everyday-problems

# Use the default (developer tools)
product-ideas run --focus-preset dev-tools
```

### Use a Custom Focus

```bash
# Describe exactly what you're looking for
product-ideas run --focus "Focus on mobile apps for pet owners, including pet care tracking, vet appointment management, and social features for pet communities"

# Another example
product-ideas run --focus "Focus on tools that help remote teams collaborate asynchronously across time zones"
```

### List Available Presets

```bash
product-ideas presets
```

## Configuration File

Set a default focus in your `config.yaml`:

```yaml
# Option 1: Use a preset as default
analysis:
  focus_preset: consumer-lifestyle

# Option 2: Use custom focus as default
analysis:
  focus: "Focus on productivity apps for freelancers and independent contractors"

# Option 3: Define your own reusable presets
analysis:
  focus_preset: my-niche  # Use your custom preset
  presets:
    my-niche:
      description: "My niche market"
      focus_context: "Focus on apps for amateur astronomers including sky mapping, equipment tracking, and observation logging"
    another-preset:
      description: "Another category"
      focus_context: "Focus on tools for home brewers and craft beverage makers"
```

## How It Works

1. **Focus Resolution**: The tool checks for focus in this order:
   - CLI `--focus` flag (highest priority)
   - CLI `--focus-preset` flag
   - Config file `analysis.focus`
   - Config file `analysis.focus_preset`
   - Default "dev-tools" preset

2. **Prompt Injection**: Your focus description is injected into the AI analysis prompts, guiding the model to:
   - Identify relevant pain points for your target audience
   - Filter out unrelated product ideas
   - Generate proposals tailored to your focus area

3. **Persistence**: Each analysis run stores the focus used, so you can see what focus was active when reviewing past results.

## Built-in Presets

| Preset | Best For |
|--------|----------|
| `dev-tools` | Developer tools, APIs, SDKs, CLI tools, libraries |
| `consumer-lifestyle` | Mobile/web apps for entertainment, hobbies, fitness, daily life |
| `group-coordination` | Tools for teams, families, friends coordinating activities |
| `everyday-problems` | Apps solving household, organization, budgeting, life admin |

## Tips

1. **Be Specific**: More specific focus descriptions yield better results. Instead of "mobile apps", try "mobile apps for parents managing multiple children's schedules".

2. **Include Target Users**: Mention who the apps are for. "Tools for small restaurant owners" is better than "restaurant tools".

3. **Combine Presets with Custom**: Start with a preset to get a feel for results, then create a custom focus to narrow down.

4. **Experiment**: Use CLI flags to quickly try different focuses without editing config:
   ```bash
   product-ideas run --focus-preset consumer-lifestyle --top-n 1
   product-ideas run --focus "apps for seniors" --top-n 1
   ```

## Troubleshooting

**Q: My results still look like developer tools**
A: Check that your focus is being applied:
```bash
product-ideas status
# Look for "Active Focus:" line
```

**Q: I get "Unknown preset" error**
A: List available presets with `product-ideas presets` and check spelling.

**Q: Can I use multiple focuses at once?**
A: Not in a single run. Run the tool multiple times with different focuses, or create a custom focus that combines aspects of multiple categories.
