# Feature Specification: Custom Discovery Focus

**Feature Branch**: `002-custom-discovery-focus`
**Created**: 2026-01-16
**Status**: Draft
**Input**: User description: "right now it mainly hunts for dev tools... However, I would also love to have something for regular people, like mobile/web apps for fun or which would solve regular problems, e.g. shopping list (but we don't want that particular app). another example, would be, some problems what would solve something for a group of people (who does something together). Tool should allow specifying what to look for, so I can define this"

## Clarifications

### Session 2026-01-16

- Q: How does the focus description influence AI analysis? → A: Focus is injected as context into existing prompts (single parameterized template approach)
- Q: Can users define their own presets beyond the 4 built-in ones? → A: Yes, users can define custom presets in config in addition to built-in presets
- Q: What happens if a user-defined preset name conflicts with a built-in? → A: System rejects duplicate names with an error

## Problem Statement

The current product idea discovery tool is hardcoded to focus on developer tools and technical products. Users want to discover product ideas across different domains—consumer apps, lifestyle products, group activity tools, and everyday problem solvers—but cannot configure what types of ideas the tool should prioritize during analysis.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Define Discovery Focus via Configuration (Priority: P1)

As a user, I want to specify what types of product ideas the tool should look for by editing a configuration file, so I can tailor the discovery process to my interests (e.g., consumer apps for regular people instead of dev tools).

**Why this priority**: This is the core feature enabling all other use cases. Without the ability to define a focus, users remain limited to dev tools only.

**Independent Test**: Can be fully tested by editing the config file with a custom focus category and running the analysis to verify results match the specified focus.

**Acceptance Scenarios**:

1. **Given** a config file with focus set to "consumer apps for everyday problems", **When** I run the analysis, **Then** the generated proposals prioritize consumer-facing solutions over developer tools
2. **Given** a config file with focus set to "group activity coordination", **When** I run the analysis, **Then** the tool identifies pain points related to people coordinating activities together
3. **Given** no focus specified in config, **When** I run the analysis, **Then** the tool uses the default focus (developer tools) for backward compatibility

---

### User Story 2 - Use Preset Focus Categories (Priority: P2)

As a user, I want to choose from predefined focus categories (e.g., "consumer apps", "group activities", "lifestyle/fun", "productivity for non-developers"), so I can quickly configure the tool without writing custom descriptions.

**Why this priority**: Presets make the feature accessible to users who don't want to craft custom focus descriptions, lowering the barrier to use.

**Independent Test**: Can be tested by selecting a preset category and verifying the analysis output reflects that category's focus.

**Acceptance Scenarios**:

1. **Given** I select the "consumer-lifestyle" preset, **When** I run the analysis, **Then** results focus on mobile/web apps for entertainment, hobbies, and daily life
2. **Given** I select the "group-coordination" preset, **When** I run the analysis, **Then** results focus on tools helping groups of people coordinate shared activities
3. **Given** I select the "everyday-problems" preset, **When** I run the analysis, **Then** results focus on solutions for common daily challenges (errands, household management, personal organization)

---

### User Story 3 - Specify Focus via CLI Flag (Priority: P3)

As a user, I want to override the configured focus using a command-line flag, so I can quickly experiment with different focus areas without editing the config file.

**Why this priority**: Provides flexibility for power users and quick experimentation, but config-based workflow covers the primary use case.

**Independent Test**: Can be tested by running the CLI with a `--focus` flag and verifying results differ from the default config.

**Acceptance Scenarios**:

1. **Given** config has focus "dev-tools", **When** I run `product-ideas run --focus "consumer apps"`, **Then** analysis uses "consumer apps" focus instead of config value
2. **Given** I use `--focus-preset consumer-lifestyle`, **When** I run analysis, **Then** the preset's focus description is applied
3. **Given** both `--focus` and `--focus-preset` are provided, **When** I run analysis, **Then** the tool reports an error explaining only one can be used

---

### Edge Cases

- What happens when the focus description is empty or whitespace-only? → System uses default focus and logs a warning
- What happens when the focus description is extremely long (>1000 characters)? → System truncates with warning and uses first 1000 characters
- What happens when a preset name doesn't exist? → System shows available presets and exits with helpful error
- How does the system handle focus descriptions with special characters or non-English text? → System accepts UTF-8 text; special characters are preserved in prompts
- What happens when a user-defined preset has the same name as a built-in preset? → System rejects with an error listing the conflicting name and available built-in presets

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow users to define a custom focus description in the configuration file under `analysis.focus`
- **FR-002**: System MUST provide at least 4 built-in preset focus categories: "dev-tools" (default), "consumer-lifestyle", "group-coordination", "everyday-problems"
- **FR-002a**: System MUST allow users to define custom presets in the configuration file under `analysis.presets`, which are available alongside built-in presets
- **FR-003**: System MUST accept a `--focus` CLI flag to override the configured focus with a custom description
- **FR-004**: System MUST accept a `--focus-preset` CLI flag to select a predefined focus category
- **FR-005**: System MUST inject the focus description as context into existing AI prompts (single parameterized template) for summarization, gap analysis, and proposal generation
- **FR-006**: System MUST fall back to the default "dev-tools" focus when no focus is specified
- **FR-007**: System MUST display the active focus in status output and at the start of analysis runs
- **FR-008**: System MUST validate that `--focus` and `--focus-preset` are mutually exclusive
- **FR-009**: System MUST persist the focus used for each analysis run in the database for reproducibility

### Key Entities

- **FocusPreset**: A named, predefined focus configuration containing a name, description, and example target domains
- **AnalysisFocus**: The active focus for a given analysis run, either from config, preset, or CLI override; stored with run metadata

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can configure and run analysis with a custom focus in under 2 minutes
- **SC-002**: At least 80% of generated proposals match the specified focus category when reviewed by the user
- **SC-003**: Users can switch between focus areas (e.g., dev-tools to consumer apps) without modifying source code
- **SC-004**: All 4 preset categories produce distinctly different proposal themes when run on the same scraped data
- **SC-005**: Focus configuration changes take effect on the next run without requiring application restart

## Assumptions

- Users understand their target domain well enough to write or select an appropriate focus description
- The AI model can interpret natural language focus descriptions to bias its analysis appropriately
- Existing scraped data from ProductHunt, Reddit, Twitter, and HackerNews contains signals relevant to multiple product categories, not just developer tools
- Presets provide reasonable starting points; users can create custom focus descriptions for niche domains

## Out of Scope

- Automatic focus detection based on user history or preferences
- Multiple simultaneous focus areas in a single run
- Focus-specific scraping sources (e.g., different subreddits per focus)
- Training or fine-tuning models for specific focus areas
