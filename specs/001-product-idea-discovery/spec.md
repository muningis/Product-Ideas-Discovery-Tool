# Feature Specification: Product Idea Discovery Tool

**Feature Branch**: `001-product-idea-discovery`
**Created**: 2026-01-16
**Status**: Draft
**Input**: User description: "A CLI tool that aggregates data from ProductHunt, Reddit, Twitter/X, and HackerNews to identify market gaps in consumer utility applications and generate AI-powered product proposals."

## Clarifications

### Session 2026-01-16

- Q: What is the data retention policy for scraped data and analysis results? → A: Keep data indefinitely (manual cleanup only)
- Q: How many sources must succeed for analysis to proceed? → A: Minimum 2 sources required for cross-reference validity
- Q: How should API credentials be stored and accessed? → A: Environment variables only (standard CLI practice)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Full Discovery Pipeline (Priority: P1)

As an entrepreneur or product manager, I want to run a complete market research pipeline that scrapes multiple platforms, analyzes the data, and generates product proposals so that I can identify viable product opportunities without manual research.

**Why this priority**: This is the core value proposition - end-to-end market gap discovery. Without this, the tool provides no actionable output.

**Independent Test**: Can be fully tested by running the `product-ideas run` command and verifying that a complete markdown report with identified gaps and proposals is generated.

**Acceptance Scenarios**:

1. **Given** the tool is installed and configured with API keys, **When** I run `product-ideas run --days 90`, **Then** the system scrapes all four sources, analyzes the data, and produces a markdown report with identified market gaps and at least one product proposal.

2. **Given** I want to limit sources, **When** I run `product-ideas run --sources ph,reddit`, **Then** only ProductHunt and Reddit are scraped and analyzed.

3. **Given** the full pipeline is running, **When** I check progress, **Then** I can see which stage is currently executing and approximate progress.

---

### User Story 2 - Scrape Data Sources (Priority: P2)

As a researcher, I want to scrape data from ProductHunt, Reddit, Twitter/X, and HackerNews independently so that I can collect raw market data for later analysis or custom processing.

**Why this priority**: Scraping is a prerequisite for analysis but has standalone value for users who want raw data.

**Independent Test**: Can be tested by running `product-ideas scrape` and verifying data is stored in the local database with correct schema.

**Acceptance Scenarios**:

1. **Given** the tool is configured, **When** I run `product-ideas scrape --sources all --days 60`, **Then** data from all four sources for the last 60 days is collected and stored locally.

2. **Given** a source is temporarily unavailable, **When** scraping encounters errors, **Then** the system retries with backoff and continues with other sources, logging failures.

3. **Given** I previously scraped data, **When** I run scrape again, **Then** only new content is fetched (no duplicates stored).

---

### User Story 3 - Analyze Collected Data (Priority: P3)

As an analyst, I want to run AI-powered analysis on previously scraped data so that I can generate insights without re-scraping.

**Why this priority**: Enables iterative analysis without network calls, saving time and API costs.

**Independent Test**: Can be tested by running `product-ideas analyze` on existing database and verifying structured analysis output.

**Acceptance Scenarios**:

1. **Given** scraped data exists in the database, **When** I run `product-ideas analyze`, **Then** the AI pipeline processes the data and produces cross-referenced findings with confidence scores.

2. **Given** I want to reuse previous analysis, **When** I run `product-ideas analyze --use-cache`, **Then** cached AI responses are used where available, reducing API costs.

3. **Given** analysis is complete, **When** I run `product-ideas analyze --validate`, **Then** findings are validated against original evidence and low-confidence claims are flagged.

---

### User Story 4 - Generate Product Proposals (Priority: P4)

As a founder, I want to generate product proposals from identified gaps using my own template so that proposals match my organization's format and requirements.

**Why this priority**: Proposal generation is the final output step; requires analysis to be complete first.

**Independent Test**: Can be tested by running `product-ideas generate` with a custom template and verifying the output matches the template structure.

**Acceptance Scenarios**:

1. **Given** analysis with identified gaps exists, **When** I run `product-ideas generate --top-n 3`, **Then** product proposals are generated for the top 3 market gaps.

2. **Given** I have a custom proposal template, **When** I run `product-ideas generate --template ./my-template.md`, **Then** proposals follow my template structure.

3. **Given** multiple gaps are identified, **When** I generate proposals, **Then** each proposal includes supporting evidence from the research data.

---

### User Story 5 - Manage Cache and Export Data (Priority: P5)

As a power user, I want to manage the analysis cache and export collected data so that I can control storage and integrate with other tools.

**Why this priority**: Utility features that support the main workflows but are not core functionality.

**Independent Test**: Can be tested by running cache and export commands and verifying expected file operations.

**Acceptance Scenarios**:

1. **Given** cached analysis exists, **When** I run `product-ideas cache clear`, **Then** all cached AI responses are deleted.

2. **Given** data exists in the database, **When** I run `product-ideas export --format json --output ./data.json`, **Then** data is exported in JSON format to the specified path.

3. **Given** I want status visibility, **When** I run `product-ideas status`, **Then** I see database stats, last scrape date, and cache state.

---

### Edge Cases

- What happens when all external sources are rate-limited or unavailable?
  - System should gracefully degrade, use cached data if available, and clearly report which sources failed. Analysis requires minimum 2 sources; abort with clear error if threshold not met.

- How does the system handle API key misconfiguration?
  - System should validate environment variables on startup and provide clear error messages indicating which required environment variables are missing or invalid.

- What happens when scraped content is primarily spam or low-quality?
  - System filters by engagement thresholds and deduplicates content; warns user if data quality is below threshold.

- How does the system handle very large datasets that exceed AI token limits?
  - System batches content and summarizes incrementally; large datasets are processed in chunks.

- What happens when the proposal template is malformed?
  - System validates template structure before generation and reports specific parsing errors.

## Requirements *(mandatory)*

### Functional Requirements

**Data Collection**

- **FR-001**: System MUST scrape product launches, descriptions, and comments from ProductHunt for a configurable time range (default 90 days)
- **FR-002**: System MUST scrape posts, comments, and metadata from configurable Reddit subreddits
- **FR-003**: System MUST scrape tweets, engagement metrics, and reply threads from Twitter/X via unofficial methods
- **FR-004**: System MUST scrape stories, comments, and metadata from HackerNews via the Algolia API
- **FR-005**: System MUST implement rate limiting with configurable delays between requests
- **FR-006**: System MUST handle pagination and infinite scroll patterns across all sources
- **FR-007**: System MUST deduplicate content using content hashing

**Data Storage**

- **FR-008**: System MUST store raw scraped data in a local database with source tracking
- **FR-009**: System MUST normalize content into standardized format with engagement scores
- **FR-010**: System MUST cache AI analysis responses to avoid redundant API calls
- **FR-011**: System MUST track analysis run history with timestamps and status
- **FR-024**: System MUST retain all scraped data and analysis results indefinitely; cleanup is user-initiated via explicit commands only

**AI Analysis**

- **FR-012**: System MUST summarize scraped data by source, extracting themes, pain points, and feature requests
- **FR-013**: System MUST cross-reference findings across all sources to identify common patterns
- **FR-014**: System MUST validate findings against source evidence and assign confidence scores
- **FR-015**: System MUST identify market gaps by analyzing unmet needs and product shortcomings
- **FR-016**: System MUST generate product proposals that address identified gaps with supporting evidence

**CLI Interface**

- **FR-017**: System MUST provide commands for full pipeline execution, individual stages, and utilities
- **FR-018**: System MUST support configuration via YAML file and environment variables
- **FR-026**: System MUST load API credentials exclusively from environment variables; credentials MUST NOT be stored in or read from config files
- **FR-019**: System MUST display progress and status information during long-running operations
- **FR-020**: System MUST support JSON and human-readable output formats

**Error Handling**

- **FR-021**: System MUST implement exponential backoff with jitter for rate-limited requests
- **FR-022**: System MUST continue processing other sources when one source fails
- **FR-025**: System MUST require a minimum of 2 successfully scraped sources before proceeding to analysis; abort with clear error if fewer than 2 sources succeed
- **FR-023**: System MUST validate AI responses and retry with clearer prompts on invalid output

### Key Entities

- **RawPost**: Scraped content from a source; includes source identifier, external ID, raw JSON data, and scrape timestamp
- **NormalizedContent**: Standardized content record; includes content type (product launch, user request, complaint, feature request, discussion), title, body, engagement score, source, URL, and timestamps
- **AnalysisCache**: Cached AI response; includes pipeline stage, input hash, output data, model used, tokens consumed, and timestamp
- **AnalysisRun**: Execution record; includes run ID, date range, sources used, output path, status, and timestamps
- **MarketGap**: Identified opportunity; includes gap description, demand signal strength, competitive landscape analysis, and supporting evidence from each source
- **ProductProposal**: Generated proposal; includes problem statement, solution approach, evidence references, and filled template content

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Full pipeline produces a complete report with at least 3 identified market gaps from a 90-day data range
- **SC-002**: System successfully scrapes 100+ items from each configured source in a single run
- **SC-003**: 80% or more of high-confidence findings can be traced back to specific source evidence
- **SC-004**: Generated proposals directly address identified gaps with cited evidence from at least 2 sources
- **SC-005**: Full pipeline completes within 30 minutes for a standard 90-day, 4-source run
- **SC-006**: Users can successfully configure and run the tool on first attempt following documentation
- **SC-007**: Cached analysis reduces AI API costs by 50%+ on subsequent runs with unchanged data
- **SC-008**: System recovers gracefully from source failures, completing analysis with available data

## Assumptions

- Users have valid API keys for the AI service (Claude/Anthropic) set in environment variables
- Target platforms (ProductHunt, Reddit, Twitter/X, HackerNews) maintain their current structure and accessibility
- twscrape library remains functional for Twitter/X scraping; Nitter instances serve as optional fallback
- Users are running on systems with Python 3.11+ available
- Local storage is available for SQLite database (typically under 1GB for 90-day data)
- Users understand that web scraping may be subject to platform terms of service
