# Feature Specification: Enhanced Refinement Workflow

**Feature Branch**: `004-enhanced-refinement-workflow`
**Created**: 2026-01-16
**Status**: Draft
**Input**: User description: "when refining an idea, let me propose specific idea based on that. When refining an idea, it should do same broad scope - research, analyze, conclude, verify & search based on conclusion, provide final output based on template"

## Clarifications

### Session 2026-01-16

- Q: How should interrupted pipeline state be persisted for resumption (FR-010)? → A: JSON file in output directory (e.g., `refined-{id}.state.json`)
- Q: How should confidence scores for conclusions be calculated (SC-004)? → A: Three-tier scale: High (verified + no contradictions), Medium (partial verification), Low (unverified or contradicted)
- Q: Which stages should be skippable and how (FR-008)? → A: Analyze and Verify stages skippable via `--quick` flag (keeps Research, Conclude, Output)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - User-Defined Idea Proposals (Priority: P1)

When refining an existing proposal, users can provide their own specific product idea direction rather than letting the system enhance the original proposal automatically. This allows users to leverage the existing market research and evidence while steering the final proposal toward their vision.

**Why this priority**: This is the core new capability that differentiates enhanced refinement from the existing refinement flow. Without this, users cannot inject their own ideas into the refinement process.

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1 --idea "A mobile app that uses AI to track mood patterns"` and verify the refined proposal incorporates the user's specific idea direction while preserving original evidence.

**Acceptance Scenarios**:

1. **Given** an existing proposal about mental health tools, **When** user provides idea "A mobile app that uses AI to track mood patterns", **Then** the refined proposal uses this specific direction while incorporating original evidence about mental health market needs.

2. **Given** an existing proposal with market evidence, **When** user provides a specific product idea, **Then** the refined proposal validates the user's idea against the original evidence and highlights alignments/gaps.

3. **Given** an existing proposal, **When** user provides no specific idea (uses existing flow), **Then** the system continues to enhance the original proposal automatically as before.

---

### User Story 2 - Multi-Stage Research Pipeline (Priority: P1)

The refinement process follows a structured pipeline: Research (gather data) → Analyze (find patterns) → Conclude (form hypotheses) → Verify & Search (validate conclusions with additional searches) → Final Output (generate proposal). Each stage builds on the previous, creating a comprehensive analysis.

**Why this priority**: This structured approach ensures thorough validation and produces higher-quality proposals with better evidence backing. It's fundamental to the enhanced refinement workflow.

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1 --verbose` and verify the output shows all 5 stages executing in order with clear stage transitions and intermediate results.

**Acceptance Scenarios**:

1. **Given** a proposal to refine, **When** the refinement starts, **Then** the system executes Research stage (gathering initial web search data) and reports progress.

2. **Given** research data collected, **When** Analysis stage runs, **Then** the system identifies patterns, themes, and key insights from the data.

3. **Given** analysis complete, **When** Conclusion stage runs, **Then** the system forms testable hypotheses about market opportunity and product viability.

4. **Given** conclusions formed, **When** Verify & Search stage runs, **Then** the system generates targeted search queries specifically to validate or challenge the conclusions.

5. **Given** verification complete, **When** Final Output stage runs, **Then** the system generates a proposal incorporating all evidence, analysis, and verified conclusions.

---

### User Story 3 - Verification-Driven Search (Priority: P2)

After forming initial conclusions from research and analysis, the system generates new targeted search queries specifically designed to verify or challenge those conclusions. This ensures conclusions are not based on confirmation bias.

**Why this priority**: While the basic pipeline works without this, verification searches significantly improve the quality and reliability of conclusions. It prevents the system from generating proposals based on potentially weak or unvalidated assumptions.

**Independent Test**: Run refinement with `--verbose` and verify that search queries in the Verify stage are different from initial Research queries and specifically target the conclusions formed.

**Acceptance Scenarios**:

1. **Given** a conclusion "Market for AI writing assistants is growing 40% annually", **When** verification search runs, **Then** queries include variations like "AI writing assistant market growth rate 2025" and "AI writing tools adoption statistics".

2. **Given** multiple conclusions formed, **When** verification runs, **Then** at least one verification query is generated per major conclusion (up to max queries limit).

3. **Given** verification search finds contradicting evidence, **When** final output is generated, **Then** the conclusion is adjusted or noted as having mixed evidence.

---

### User Story 4 - Stage-by-Stage Progress Visibility (Priority: P2)

Users see detailed progress for each pipeline stage including: current stage name, what the stage is doing, key findings at each stage, and estimated progress within each stage.

**Why this priority**: Detailed progress helps users understand what the system is doing, builds confidence in the results, and provides transparency into the analysis process. Also useful for debugging and improvement.

**Independent Test**: Run `product-ideas refine --from-report output/report.md --proposal 1` and verify console shows stage names, progress indicators, and intermediate findings.

**Acceptance Scenarios**:

1. **Given** refinement is running, **When** each stage starts, **Then** console displays stage name with a status indicator (e.g., "[Research] Gathering market data...").

2. **Given** Research stage running, **When** web searches complete, **Then** console shows count of results found (e.g., "Found 15 relevant facts across 3 searches").

3. **Given** Analysis stage running, **When** patterns are identified, **Then** console shows summary (e.g., "Identified 4 key themes: market growth, user needs, competition, trends").

4. **Given** all stages complete, **When** final output is ready, **Then** console shows summary of the entire pipeline (stages completed, evidence gathered, confidence level).

---

### Edge Cases

- What happens when user provides an idea that contradicts all existing evidence?
  - System should note the contradiction and still attempt to find supporting evidence through verification searches, but flag the proposal as having low evidence support.

- How does the system handle a verification search that returns no results?
  - System continues with available evidence and notes which conclusions could not be verified.

- What if the user's provided idea is too vague to guide refinement?
  - System prompts for more specifics or proceeds with general enhancement if user confirms.

- What happens if API rate limits are hit during multi-stage pipeline?
  - System pauses with retry backoff, saves intermediate state, and resumes from last completed stage.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept an optional `--idea` parameter in the refine command to specify user's product idea direction.

- **FR-002**: System MUST execute refinement in 5 sequential stages: Research, Analyze, Conclude, Verify, Output.

- **FR-003**: System MUST preserve all existing evidence from the original proposal when incorporating user's specific idea.

- **FR-004**: System MUST generate verification search queries based on conclusions formed during the Conclude stage.

- **FR-005**: System MUST display stage-by-stage progress with clear indicators of current stage and intermediate findings.

- **FR-006**: System MUST support verbose mode (`--verbose`) showing detailed intermediate results at each stage.

- **FR-007**: System MUST handle user ideas that have no supporting evidence by flagging the proposal with confidence warning.

- **FR-008**: System MUST support `--quick` flag to skip Analyze and Verify stages for faster refinement (executes only Research → Conclude → Output).

- **FR-009**: System MUST maintain backwards compatibility - existing `refine` command without `--idea` continues to work as before.

- **FR-010**: System MUST save intermediate stage results to allow resumption if pipeline is interrupted.

- **FR-011**: System MUST produce final output using the existing template system with all gathered evidence.

- **FR-012**: System MUST limit verification searches to a configurable maximum (default: 3) to control costs.

### Key Entities *(include if feature involves data)*

- **RefinementPipeline**: Orchestrates the 5-stage process, manages state transitions, handles progress callbacks.

- **PipelineStage**: Represents a single stage (Research, Analyze, Conclude, Verify, Output) with input/output contracts.

- **PipelineState**: Intermediate state object passed between stages containing accumulated evidence, analysis results, and conclusions. Persisted as JSON file (`refined-{id}.state.json`) in output directory for resumption.

- **Conclusion**: A hypothesis formed during analysis with supporting evidence, verification status, and confidence level (High: verified + no contradictions, Medium: partial verification, Low: unverified or contradicted).

- **VerificationResult**: Result of verification search for a specific conclusion, includes confirming/contradicting evidence.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can provide specific idea directions for refinement, and 90% of refined proposals reflect the user's intended direction when an idea is provided.

- **SC-002**: All 5 pipeline stages execute successfully in sequence, with clear progress visibility for each stage.

- **SC-003**: Verification searches generate at least 2 distinct queries per major conclusion (up to max limit).

- **SC-004**: Refined proposals include evidence confidence indicators showing which conclusions were verified vs. unverified.

- **SC-005**: Pipeline interruptions can be resumed from the last completed stage without re-running earlier stages.

- **SC-006**: Backwards compatibility maintained - all existing refine command tests continue to pass.

- **SC-007**: Stage progress is visible to users within 1 second of each stage transition.

## Assumptions

- Users have a Perplexity API key configured for web search functionality (same as existing refinement).
- The existing proposal template system will be extended to support new evidence categories.
- Pipeline stage timeouts will use sensible defaults (30 seconds per search, 60 seconds for AI analysis).
- Users prefer thoroughness over speed for refinement - the multi-stage approach trades speed for quality.
- The existing `ProductProposal` model can be extended to include conclusion verification metadata.
