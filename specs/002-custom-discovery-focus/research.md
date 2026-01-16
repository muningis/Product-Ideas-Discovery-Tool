# Research: Custom Discovery Focus

**Feature**: 002-custom-discovery-focus
**Date**: 2026-01-16

## Research Topics

### 1. Prompt Parameterization Pattern

**Question**: How to inject focus context into existing prompts without breaking current functionality?

**Decision**: Use Python string formatting with a `{focus_context}` placeholder in prompt templates.

**Rationale**:
- Existing prompts already use `.format()` for variables like `{source}`, `{content}`
- Adding `{focus_context}` follows the same pattern
- Default value can be empty string for backward compatibility
- No need for complex templating engine

**Alternatives Considered**:
- Jinja2 templates: Rejected - adds dependency, overkill for simple string injection
- Separate prompt files: Rejected - increases complexity, harder to maintain
- Conditional prompt sections: Rejected - adds branching logic, harder to test

**Implementation**:
```python
# In prompts.py
GAP_ANALYSIS_PROMPT = """Based on the validated findings, identify market gaps and unmet needs.
...
Market Context:
{focus_context}
...
"""

# Default focus context
DEFAULT_FOCUS_CONTEXT = """- Focus on developer tools and technical products
- Consider existing solutions and their shortcomings
- Look for underserved user segments"""
```

### 2. Preset Storage Pattern

**Question**: How to store and manage built-in presets alongside user-defined presets?

**Decision**: Built-in presets as Python dict constant, user presets in config YAML, merged at runtime.

**Rationale**:
- Built-in presets are code, not data - they ship with the tool
- User presets are configuration - they belong in config.yaml
- Merging at runtime allows overriding (with error on name collision)
- No database storage needed - presets are ephemeral config

**Alternatives Considered**:
- All presets in config: Rejected - users lose built-ins if they create config file
- Presets in database: Rejected - overkill, presets are static config not runtime data
- Presets in separate JSON file: Rejected - one more file to manage

**Implementation**:
```python
# In config.py
BUILTIN_PRESETS = {
    "dev-tools": FocusPreset(
        name="dev-tools",
        description="Developer tools and technical products",
        focus_context="Focus on developer tools, APIs, SDKs, CLI tools, and technical infrastructure."
    ),
    # ... other presets
}
```

### 3. Focus Resolution Order

**Question**: What is the precedence when multiple focus sources exist?

**Decision**: CLI flag > Config file > Built-in default

**Rationale**:
- CLI flags are explicit user intent for this run
- Config file is persistent user preference
- Built-in default ensures backward compatibility
- Standard CLI convention (explicit > configured > default)

**Implementation**:
```python
def resolve_focus(cli_focus: str | None, cli_preset: str | None, config: AppConfig) -> str:
    if cli_focus:
        return cli_focus
    if cli_preset:
        return get_preset(cli_preset).focus_context
    if config.analysis.focus:
        return config.analysis.focus
    if config.analysis.focus_preset:
        return get_preset(config.analysis.focus_preset).focus_context
    return get_preset("dev-tools").focus_context  # default
```

### 4. Focus Persistence in Database

**Question**: How to store the focus used for each analysis run?

**Decision**: Add `focus_description` text column to `analysis_runs` table.

**Rationale**:
- Simple string storage matches the parameterized approach
- Can reconstruct what focus was used for any past run
- No need for separate focus_presets table - store resolved description
- Existing SQLite schema supports ALTER TABLE

**Alternatives Considered**:
- Store preset name only: Rejected - preset definitions may change over time
- Store both name and description: Rejected - redundant, description is sufficient
- Separate focus_history table: Rejected - overkill for simple audit trail

### 5. Built-in Preset Definitions

**Question**: What should each built-in preset's focus context say?

**Decision**: Four presets with distinct, actionable focus contexts:

| Preset | Focus Context |
|--------|---------------|
| `dev-tools` | Focus on developer tools, APIs, SDKs, CLI tools, libraries, and technical infrastructure. Target users are software developers and technical teams. |
| `consumer-lifestyle` | Focus on mobile and web apps for entertainment, hobbies, fitness, social activities, and daily life enhancement. Target users are everyday consumers looking for useful or enjoyable apps. |
| `group-coordination` | Focus on tools that help groups of people coordinate shared activities, events, schedules, and collaborative tasks. Target users are friends, families, teams, or communities doing things together. |
| `everyday-problems` | Focus on apps solving common daily challenges: household management, personal organization, errands, budgeting, and life admin. Target users are busy individuals seeking practical solutions. |

**Rationale**:
- Each preset has distinct target users to guide AI analysis
- Descriptions are specific enough to bias results but general enough for broad matching
- Cover the categories mentioned in the original feature request

## Resolved Items

All NEEDS CLARIFICATION items from spec have been resolved:

1. ✅ Focus injection method → Parameterized prompt templates
2. ✅ Preset storage → Built-in Python dict + user config YAML
3. ✅ Focus resolution order → CLI > Config > Default
4. ✅ Database storage → Text column in analysis_runs
5. ✅ Preset definitions → Four distinct focus contexts defined
