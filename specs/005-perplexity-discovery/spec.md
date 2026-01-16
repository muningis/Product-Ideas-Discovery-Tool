# Feature Specification: Perplexity Integration in Discovery Phase

**Feature Branch**: `005-perplexity-discovery`
**Created**: 2026-01-16
**Status**: Draft
**Input**: User description: "In discovery phase, we should also use Perplexity to find more information."

## Clarifications

### Session 2026-01-16

- Q: Should Perplexity be included when users specify `--sources all`? → A: Include in "all" only if `PERPLEXITY_API_KEY` is set (auto-detect)
- Q: How should users monitor Perplexity API usage? → A: Show Perplexity and Claude API query counts in `status` command output

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enhanced Discovery with Web Search (Priority: P1)

As a researcher using the discovery tool, I want the scraping phase to also query Perplexity for market trends and insights so that I get a more comprehensive view of market opportunities beyond just the four social platforms.

**Why this priority**: This is the core enhancement - integrating Perplexity into discovery provides richer context and market intelligence that the existing scrapers cannot capture (industry reports, news articles, competitor analysis).

**Independent Test**: Can be fully tested by running `product-ideas scrape --sources all,perplexity` and verifying that Perplexity results are stored in the database alongside other source data.

**Acceptance Scenarios**:

1. **Given** the tool is configured with a valid Perplexity API key, **When** I run `product-ideas scrape --sources perplexity` or include perplexity in the sources list, **Then** the system performs web searches via Perplexity and stores the results in the database.

2. **Given** `PERPLEXITY_API_KEY` environment variable is set, **When** I run `product-ideas scrape --sources all`, **Then** Perplexity is automatically included alongside social platform scraping; if the API key is not set, Perplexity is silently skipped.

3. **Given** Perplexity API key is not configured, **When** I try to use Perplexity as a source, **Then** the system displays a clear error message about the missing API key and continues with other sources if requested.

---

### User Story 2 - Focus-Aware Perplexity Queries (Priority: P2)

As a researcher with a specific focus area, I want Perplexity searches to be tailored to my configured focus so that the web search results are relevant to my market research goals.

**Why this priority**: Without focus-aware queries, Perplexity searches would be too generic. This ensures the additional data source provides targeted, actionable insights.

**Independent Test**: Can be tested by running discovery with `--focus "productivity tools for remote teams"` and verifying that Perplexity queries include this focus context.

**Acceptance Scenarios**:

1. **Given** I have set a focus via `--focus` or config, **When** Perplexity scraping runs, **Then** the generated search queries incorporate the focus description to retrieve relevant market data.

2. **Given** I'm using a focus preset like "dev-tools", **When** Perplexity scraping runs, **Then** the queries reflect developer tools market research topics.

3. **Given** no focus is specified, **When** Perplexity scraping runs, **Then** the system uses the default "dev-tools" focus context for generating queries.

---

### User Story 3 - Configurable Query Generation (Priority: P3)

As a power user, I want to control how many Perplexity queries are generated and what topics they cover so that I can balance API costs with research depth.

**Why this priority**: Perplexity API calls have costs; users need control over the number of queries to manage expenses while still getting useful data.

**Independent Test**: Can be tested by configuring `perplexity.queries_per_run: 5` in config and verifying exactly 5 queries are executed.

**Acceptance Scenarios**:

1. **Given** I configure `perplexity.queries_per_run: 3` in my config, **When** I run Perplexity scraping, **Then** exactly 3 search queries are generated and executed.

2. **Given** I want custom query templates, **When** I provide `perplexity.query_templates` in config, **Then** the system uses my templates combined with the focus context.

3. **Given** default configuration, **When** Perplexity scraping runs, **Then** the system generates a reasonable number of queries (default: 5) covering market trends, pain points, and competitive landscape.

---

### Edge Cases

- What happens when Perplexity API is rate-limited?
  - System implements exponential backoff with jitter (already exists in PerplexityClient). After max retries, logs the failure and continues with available data.

- What happens when Perplexity returns no citations for a query?
  - The response text and extracted facts are still stored; the citations list is empty but the data remains usable for analysis.

- How does the system handle duplicate information between Perplexity and other sources?
  - Deduplication happens at the analysis phase via cross-referencing. Raw Perplexity data is stored separately with its own source identifier.

- What happens if all Perplexity queries fail?
  - System continues with other sources if minimum source threshold is met. If only Perplexity was requested and it fails, exit with clear error.

## Requirements *(mandatory)*

### Functional Requirements

**Perplexity Integration**

- **FR-001**: System MUST support "perplexity" as a valid source option in the `--sources` flag alongside existing sources (producthunt, reddit, twitter, hackernews).

- **FR-001a**: When `--sources all` is specified, system MUST automatically include Perplexity if `PERPLEXITY_API_KEY` environment variable is set; if not set, Perplexity is silently skipped from "all" without error.

- **FR-002**: System MUST generate search queries based on the active focus context (from `--focus`, `--focus-preset`, config, or default).

- **FR-003**: System MUST store Perplexity search results in the database using the existing data storage patterns, with source identifier "perplexity".

- **FR-004**: System MUST normalize Perplexity results into the standard content format used by analysis pipeline, including: response text, citations, extracted facts, and relevance score.

- **FR-005**: System MUST respect the configured number of queries per run (default: 5, max: 10).

**Query Generation**

- **FR-006**: System MUST generate diverse queries covering multiple research angles when given a focus context: market trends, user pain points, competitive landscape, emerging solutions, and industry statistics.

- **FR-007**: System MUST support custom query templates via configuration that can be combined with the focus context.

- **FR-008**: System MUST include the date range context in queries when `--days` is specified (e.g., "recent developments in the last 90 days").

**Error Handling**

- **FR-009**: System MUST validate Perplexity API key before attempting queries and provide clear error message if missing.

- **FR-010**: System MUST handle Perplexity API failures gracefully, continuing with other sources when available.

- **FR-011**: System MUST log each query attempt and result (success/failure) for debugging purposes.

**Observability**

- **FR-011a**: System MUST display Perplexity API query count (total queries executed) in `product-ideas status` output.

- **FR-011b**: System MUST display Claude API usage statistics (total calls, tokens used) in `product-ideas status` output.

**Configuration**

- **FR-012**: System MUST support Perplexity configuration in the YAML config file under `scraping.perplexity` section.

- **FR-013**: System MUST load Perplexity API key exclusively from `PERPLEXITY_API_KEY` environment variable.

### Key Entities

- **PerplexityQuery**: Generated search query; includes query text, focus context, date range, and query category (market_trends, pain_points, competitors, solutions, statistics).

- **WebSearchResult** (existing): Normalized Perplexity response; includes query, response_text, citations, extracted_facts, relevance_score, and fetched_at timestamp.

- **NormalizedContent** (existing, extended): Perplexity results normalized to common format with source=PERPLEXITY, allowing seamless integration with analysis pipeline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Perplexity scraping completes within 60 seconds for default 5 queries on standard network connection.

- **SC-002**: At least 80% of generated queries return non-empty results with citations when valid focus context is provided.

- **SC-003**: Perplexity data integrates seamlessly with existing analysis pipeline, appearing in cross-reference findings alongside other sources.

- **SC-004**: Users can enable/disable Perplexity via config without code changes, with clear documentation of configuration options.

- **SC-005**: System handles Perplexity API errors without crashing, logging failures and continuing with available sources.

- **SC-006**: Analysis reports that include Perplexity data show improved coverage of market intelligence (industry reports, statistics, competitor data) compared to social-only scraping.

## Assumptions

- Users have or can obtain a Perplexity API key from https://www.perplexity.ai/api-platform
- Perplexity API remains available and maintains current response format (sonar-pro model)
- The existing PerplexityClient implementation (`src/scrapers/perplexity.py`) provides sufficient functionality for discovery use cases
- Perplexity API costs are acceptable for users who choose to enable this feature
- The focus context provides sufficient guidance for generating relevant search queries
