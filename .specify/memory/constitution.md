<!--
SYNC IMPACT REPORT
==================
Version change: N/A → 1.0.0 (Initial creation)
Modified principles: N/A (new document)
Added sections:
  - Core Principles (3 principles)
  - Governance
Removed sections:
  - Section 2 (skipped per user request)
  - Section 3 (skipped per user request)
Templates requiring updates:
  - .specify/templates/plan-template.md: ✅ Compatible (Constitution Check section exists)
  - .specify/templates/spec-template.md: ✅ Compatible (no principle-specific references)
  - .specify/templates/tasks-template.md: ✅ Compatible (no principle-specific references)
  - .specify/templates/checklist-template.md: ✅ Compatible (generic structure)
  - .specify/templates/agent-file-template.md: ✅ Compatible (generic structure)
Follow-up TODOs: None
-->

# IdeaFlow Constitution

## Core Principles

### I. Simplicity (YAGNI)

Start simple and resist over-engineering. Every feature, abstraction, and dependency MUST justify its existence against immediate, concrete needs.

**Non-negotiables:**
- MUST NOT add features "for the future" - only implement what is needed now
- MUST NOT introduce abstractions until at least two concrete use cases exist
- MUST prefer deleting code over adding complexity
- MUST choose the simplest solution that works, even if less elegant

**Rationale:** Premature optimization and speculative generality are the enemies of rapid iteration. Complexity compounds; simplicity enables speed.

### II. Documentation-Driven

Every significant feature begins with written specification before implementation. Documentation is a first-class deliverable, not an afterthought.

**Non-negotiables:**
- MUST create a spec document before writing feature code
- MUST define user stories with acceptance criteria before implementation
- MUST update documentation when behavior changes
- SHOULD keep docs in sync with code through the spec workflow

**Rationale:** Writing forces clarity of thought. Specs catch design flaws early when changes are cheap. Documentation enables collaboration and onboarding.

### III. Rapid Prototyping

Favor quick iteration over perfect planning. Build, test, learn, and iterate fast. Embrace failing fast to succeed sooner.

**Non-negotiables:**
- MUST ship working increments frequently (prefer hours over days)
- MUST prioritize learning over polish in early stages
- MUST be willing to throw away code that doesn't work
- SHOULD timebox exploration and spike work

**Rationale:** In idea generation, validated learning beats theoretical planning. Working software provides feedback that documents cannot.

## Governance

This constitution defines the non-negotiable principles guiding IdeaFlow development. All contributions, reviews, and decisions MUST align with these principles.

**Amendment Process:**
1. Propose changes via documented rationale
2. Review impact on existing workflows and templates
3. Update version according to semantic versioning:
   - MAJOR: Principle removal or incompatible redefinition
   - MINOR: New principle added or materially expanded
   - PATCH: Clarifications, wording improvements
4. Update dependent templates if affected

**Compliance:**
- All PRs SHOULD be reviewed against constitution principles
- Complexity MUST be justified against Simplicity principle
- Features MUST have specs per Documentation-Driven principle

**Version**: 1.0.0 | **Ratified**: 2026-01-16 | **Last Amended**: 2026-01-16
