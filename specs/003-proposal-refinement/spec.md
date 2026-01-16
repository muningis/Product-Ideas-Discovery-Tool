# Feature Specification: Proposal Refinement & Enhanced Output

**Feature Branch**: `003-proposal-refinement`
**Created**: 2026-01-16
**Status**: Draft
**Input**: User description: "Allow re-iterate on a proposal from existing proposal. Additionally, proposals should always include these: Problem Definition, Proposed Solution, Target User, Hackathon Scope (proposal / MVP), Success Criteria. Additional technical debt: mock AI for tests, show each analysis step, more analysis output. Proposal re-iteration should use WebSearch via Perplexity API. Verify template variables. Define variables in README.md"

## Clarifications

### Session 2026-01-16

- Q: Should refined proposal overwrite original or create new file? → A: Create new separate file with referential ID linking to original
- Q: How should system handle web search/scraping failures? → A: Retry up to 3 times with smart rate limiting to avoid blocking; show scraping progress in real-time output

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Refine Existing Proposal (Priority: P1)

A user has generated a product proposal and wants to refine it with additional research. They select a specific proposal from an existing report and run a refinement process that uses web search to gather more market data, competitor analysis, and validation of the problem space.

**Why this priority**: This is the core new capability requested. Without proposal refinement, users must regenerate entire reports to improve a single idea.

**Independent Test**: Can be fully tested by running refinement on a saved proposal and verifying the output contains enhanced research data.

**Acceptance Scenarios**:

1. **Given** a report with proposals exists, **When** user runs refinement on proposal #2, **Then** system fetches the proposal data and initiates refinement workflow
2. **Given** a proposal is selected for refinement, **When** refinement runs, **Then** system performs web searches to gather additional market data
3. **Given** web search completes, **When** results are processed, **Then** refined proposal includes new evidence and validation
4. **Given** refinement completes, **When** output is generated, **Then** the refined proposal follows the standard template with all required sections

---

### User Story 2 - Standardized Proposal Template (Priority: P1)

All generated proposals (both initial and refined) must include a consistent set of sections: Problem Definition, Proposed Solution, Target User, Hackathon Scope, and Success Criteria. Users need to understand the template variables available.

**Why this priority**: Essential for proposal quality and consistency. Without standardization, proposals vary in completeness and usefulness.

**Independent Test**: Can be tested by generating any proposal and verifying all required sections are present with populated content.

**Acceptance Scenarios**:

1. **Given** any proposal generation (initial or refined), **When** output is produced, **Then** all five required sections are present
2. **Given** a template is used, **When** proposal is rendered, **Then** all template variables are correctly replaced with actual content
3. **Given** README documentation, **When** user reads it, **Then** all available template variables are defined and explained

---

### User Story 3 - Verbose Analysis Progress (Priority: P2)

During the analysis pipeline, users want to see progress for each step (analyzing reddit, twitter, hackernews, producthunt) rather than only the final step. Each analysis stage should provide more detailed output about what was found.

**Why this priority**: Improves user experience and debugging. Users can understand what the tool is doing and verify data sources.

**Independent Test**: Can be tested by running analysis and verifying each source shows individual progress updates with summary statistics.

**Acceptance Scenarios**:

1. **Given** analysis is running, **When** reddit scraping starts, **Then** user sees "Analyzing Reddit..." with progress indicator
2. **Given** analysis of a source completes, **When** results are processed, **Then** user sees summary (e.g., "Found 150 posts, 45 relevant discussions")
3. **Given** multiple sources are configured, **When** analysis runs, **Then** each source shows separate progress and completion status
4. **Given** analysis stage completes, **When** moving to next stage, **Then** user sees transition message with stage name

---

### User Story 4 - Mock AI for Testing (Priority: P2)

Developers running tests should not consume API tokens. Tests must use mock AI responses to ensure reproducible, cost-free test execution.

**Why this priority**: Essential for sustainable development. Without mocks, running tests becomes expensive and tests may be flaky due to AI variability.

**Independent Test**: Can be tested by running the test suite and verifying zero API calls are made while all tests pass.

**Acceptance Scenarios**:

1. **Given** test suite runs, **When** AI calls would be made, **Then** mock responses are returned instead
2. **Given** mock AI is configured, **When** tests execute, **Then** no actual API tokens are consumed
3. **Given** mock responses exist, **When** tests verify AI behavior, **Then** results are deterministic and reproducible

---

### Edge Cases

- What happens when the selected proposal number doesn't exist in the report?
- How does the system handle web search failures or rate limits during refinement? → Retry up to 3 times with rate limiting; fail after exhausting retries
- What if the proposal template has missing/invalid variables?
- How does the system handle empty or malformed existing proposals?
- What happens when Perplexity API token is not configured?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow users to select a specific proposal from an existing report for refinement
- **FR-002**: System MUST perform web searches during proposal refinement to gather additional market data
- **FR-003**: System MUST use Perplexity API for web search functionality during refinement
- **FR-004**: System MUST support configuration of Perplexity API token via environment variable
- **FR-005**: All proposals MUST include these sections: Problem Definition, Proposed Solution, Target User, Hackathon Scope, Success Criteria
- **FR-006**: System MUST correctly replace all template variables with actual content (no unreplaced placeholders)
- **FR-007**: System MUST display progress for each data source during analysis (reddit, hackernews, producthunt, twitter)
- **FR-008**: System MUST show summary statistics after analyzing each source
- **FR-009**: Test suite MUST use mock AI responses to avoid consuming API tokens
- **FR-010**: README MUST document all available template variables and their purposes
- **FR-011**: System MUST validate that all template variables are defined before rendering
- **FR-012**: Refined proposals MUST be written to a new separate file (not overwriting the original)
- **FR-013**: Refined proposals MUST include a referential ID linking back to the original proposal for traceability
- **FR-014**: System MUST retry failed web search/scraping requests up to 3 times before failing
- **FR-015**: System MUST implement smart rate limiting to avoid network abuse and IP blocking
- **FR-016**: System MUST display real-time scraping progress showing each item as it is scraped

### Key Entities

- **Proposal**: A product idea with problem statement, solution, target users, scope, and success criteria
- **ProposalTemplate**: Defines the structure and variables for rendering proposals
- **RefinementResult**: Contains original proposal reference, web search findings, and enhanced proposal content
- **AnalysisProgress**: Tracks status and statistics for each analysis stage and data source

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can refine any proposal from an existing report in under 60 seconds (excluding web search time)
- **SC-002**: 100% of generated proposals contain all five required sections with non-empty content
- **SC-003**: Test suite runs with zero API token consumption while maintaining 80%+ code coverage
- **SC-004**: Users see progress updates for each of the configured data sources during analysis
- **SC-005**: All template variables documented in README are successfully replaced in output (0 unreplaced variables)
- **SC-006**: Refined proposals include at least 3 pieces of additional evidence from web search
- **SC-007**: Scraping operations display real-time progress for each item processed
- **SC-008**: System does not trigger rate limiting or IP blocks during normal operation (respects rate limits)

## Assumptions

- Perplexity API provides a compatible interface for web search queries
- Existing report JSON sidecar files contain sufficient data to reconstruct proposals for refinement
- Users have valid API tokens for both Anthropic (AI) and Perplexity (web search)
- The current template placeholder syntax ({{variable}}) will remain consistent
- Mock AI responses can adequately simulate real AI behavior for testing purposes

## Out of Scope

- Real-time collaboration on proposal refinement
- Automatic scheduling of refinement tasks
- Integration with other web search providers (only Perplexity for now)
- GUI/web interface for proposal refinement (CLI only)
- Caching of web search results between refinement runs
