# Data Model: Custom Discovery Focus

**Feature**: 002-custom-discovery-focus
**Date**: 2026-01-16

## Entities

### FocusPreset

Represents a named, reusable focus configuration.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Unique identifier (e.g., "dev-tools", "consumer-lifestyle") |
| `description` | string | Yes | Human-readable description for display |
| `focus_context` | string | Yes | Text injected into AI prompts |

**Validation Rules**:
- `name`: 1-50 characters, lowercase alphanumeric with hyphens only
- `description`: 1-200 characters
- `focus_context`: 1-1000 characters

**Built-in Presets** (immutable):
- `dev-tools` (default)
- `consumer-lifestyle`
- `group-coordination`
- `everyday-problems`

### AnalysisConfig (existing, modified)

Configuration for analysis pipeline.

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `model` | string | No | "claude-sonnet-4-20250514" | AI model to use |
| `batch_size` | int | No | 30 | Items per batch |
| `validation_passes` | int | No | 1 | Validation iterations |
| `focus` | string | No | null | Custom focus description (free-form) |
| `focus_preset` | string | No | null | Preset name to use |
| `presets` | dict[string, FocusPreset] | No | {} | User-defined presets |

**Validation Rules**:
- `focus` and `focus_preset` are mutually exclusive in config (warning, not error)
- If both set, `focus` takes precedence (explicit > preset)
- `presets` keys must not conflict with built-in preset names

### AnalysisRun (existing, modified)

Represents a single analysis run with its metadata.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `run_id` | string | Yes | UUID for the run |
| `status` | enum | Yes | pending/running/completed/failed |
| `created_at` | datetime | Yes | When run started |
| `completed_at` | datetime | No | When run finished |
| `final_output_path` | string | No | Path to generated report |
| `focus_description` | string | No | **NEW**: The resolved focus text used for this run |

**Migration**: Add nullable `focus_description` column to existing `analysis_runs` table.

## Relationships

```
AppConfig
└── AnalysisConfig
    ├── focus: string (optional)
    ├── focus_preset: string (optional)
    └── presets: dict[string, FocusPreset]

AnalysisRun
└── focus_description: string (resolved at runtime, persisted)
```

## State Transitions

### Focus Resolution Flow

```
Start
  │
  ├─ CLI --focus provided? ──Yes──► Use CLI focus value
  │         │
  │        No
  │         │
  ├─ CLI --focus-preset provided? ──Yes──► Lookup preset ──Found──► Use preset.focus_context
  │         │                                    │
  │        No                               Not Found
  │         │                                    │
  │         │                               ► ERROR: Invalid preset
  │         │
  ├─ Config analysis.focus set? ──Yes──► Use config focus value
  │         │
  │        No
  │         │
  ├─ Config analysis.focus_preset set? ──Yes──► Lookup preset ──Found──► Use preset.focus_context
  │         │                                         │
  │        No                                    Not Found
  │         │                                         │
  │         │                                    ► ERROR: Invalid preset
  │         │
  └─ Use "dev-tools" preset (default)
```

## Database Schema Changes

### Migration: Add focus_description to analysis_runs

```sql
ALTER TABLE analysis_runs ADD COLUMN focus_description TEXT;
```

**Backward Compatibility**: Existing rows will have NULL for focus_description, indicating they used the legacy hardcoded dev-tools focus.

## Config File Schema

```yaml
# config.yaml example
analysis:
  model: claude-sonnet-4-20250514
  batch_size: 30

  # Option 1: Use a preset
  focus_preset: consumer-lifestyle

  # Option 2: Custom focus description (takes precedence over focus_preset)
  # focus: "Focus on mobile apps for pet owners and animal lovers"

  # Option 3: Define custom presets (in addition to built-ins)
  presets:
    pet-apps:
      description: "Apps for pet owners"
      focus_context: "Focus on mobile apps for pet owners, including pet care, health tracking, and social features for pet communities."
    fitness-social:
      description: "Social fitness apps"
      focus_context: "Focus on fitness apps with strong social and community features, workout sharing, and group challenges."
```
