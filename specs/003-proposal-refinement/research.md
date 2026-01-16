# Research: Proposal Refinement & Enhanced Output

**Feature**: 003-proposal-refinement
**Date**: 2026-01-16

## Research Topics

### 1. Perplexity API Integration

**Decision**: Use the official `perplexityai` Python package with OpenAI-compatible interface

**Rationale**:
- Official SDK maintained by Perplexity
- OpenAI-compatible Chat Completions format (familiar pattern)
- Environment variable authentication (`PERPLEXITY_API_KEY`)
- Built-in retry and error handling

**Alternatives Considered**:
- Direct REST API calls: More control but more boilerplate
- PerplexiPy (third-party): Higher-level but unofficial
- OpenAI SDK with custom endpoint: Works but less explicit

**Implementation Details**:
```python
# Installation: pip install perplexityai
from perplexity import Perplexity

client = Perplexity()  # Uses PERPLEXITY_API_KEY env var
completion = client.chat.completions.create(
    model="sonar-pro",
    messages=[{"role": "user", "content": "query"}]
)
result = completion.choices[0].message.content
```

**Endpoint**: `https://api.perplexity.ai/chat/completions`
**Model**: `sonar-pro` (grounded LLM with web search)
**Auth**: Bearer token via `PERPLEXITY_API_KEY` environment variable

---

### 2. Mock AI Client Pattern

**Decision**: Use dependency injection with abstract base class and pytest fixtures

**Rationale**:
- Follows existing AIClient pattern in codebase
- No code changes needed for production path
- Deterministic test responses
- Zero API token consumption in tests

**Alternatives Considered**:
- Monkey patching: Fragile, hard to maintain
- Environment variable toggle: Leaks into production config
- respx/httpx mocking: Good for HTTP but doesn't mock business logic

**Implementation Details**:
```python
# Abstract protocol or base class
from typing import Protocol

class AIClientProtocol(Protocol):
    def call_with_json_response(self, prompt: str, ...) -> tuple[dict, int, bool]: ...

# Mock implementation
class MockAIClient:
    def __init__(self, responses: dict[str, dict]):
        self.responses = responses
        self.calls = []

    def call_with_json_response(self, prompt: str, **kwargs) -> tuple[dict, int, bool]:
        self.calls.append(prompt)
        # Return deterministic response based on stage/input
        return self.responses.get("default", {}), 0, False

# Fixture in conftest.py
@pytest.fixture
def mock_ai_client():
    return MockAIClient(responses={"default": {"product_name": "Test Product"}})
```

---

### 3. Rate Limiting Strategy

**Decision**: Exponential backoff with jitter using tenacity (existing dependency)

**Rationale**:
- Already using tenacity for Anthropic API retries
- Configurable delays avoid thundering herd
- Max 3 retries aligns with FR-014

**Alternatives Considered**:
- Fixed delay: Too predictable, may still trigger limits
- Token bucket: Overkill for single-user CLI
- No retries: Poor UX on transient failures

**Implementation Details**:
```python
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential_jitter(initial=1, max=10, jitter=2),
    reraise=True,
)
def fetch_with_retry(url: str) -> Response:
    response = requests.get(url)
    response.raise_for_status()
    return response
```

**Rate Limit Config**:
- Initial wait: 1 second
- Max wait: 10 seconds
- Jitter: ±2 seconds
- Max attempts: 3

---

### 4. Real-time Progress Display

**Decision**: Use Rich console with live updates and status spinners

**Rationale**:
- Rich already in dependencies
- Consistent with existing CLI output
- Supports nested progress (source → items)

**Alternatives Considered**:
- Print statements: No live updates
- tqdm: Different styling than Rich
- Custom solution: Unnecessary complexity

**Implementation Details**:
```python
from rich.console import Console
from rich.live import Live
from rich.table import Table

console = Console()

with console.status("[bold green]Analyzing Reddit...") as status:
    for item in items:
        status.update(f"[bold green]Analyzing Reddit... {item.title[:30]}")
        process(item)
    console.print(f"[green]✓[/green] Reddit: Found {len(items)} items, {relevant} relevant")
```

**Progress Format**:
```
⠋ Analyzing Reddit...
  → Scraped: "How I built my SaaS in 3 months"
  → Scraped: "Looking for feedback on my app"
✓ Reddit: Found 150 posts, 45 relevant discussions
⠋ Analyzing HackerNews...
```

---

### 5. Proposal Template Updates

**Decision**: Update existing template with required sections, add variable documentation to README

**Rationale**:
- Maintains backward compatibility (aliases already added for old names)
- Clear mapping between template vars and data fields
- Single source of truth in templates/proposal.md

**New Template Structure**:
```markdown
# Product Proposal: {{product_name}}

> {{tagline}}

## Problem Definition
{{problem}}

## Proposed Solution
{{solution}}

## Target User
{{target_audience}}

## Hackathon Scope
{{hackathon_scope}}

## Success Criteria
{{success_criteria}}

## Key Features
{{features}}

## Evidence
{{evidence}}

## Risks & Challenges
{{risks}}

## Next Steps
{{next_steps}}

---
*Confidence Score: {{confidence_score}}*
*Original Proposal: {{original_proposal_id}}* <!-- Only for refined proposals -->
```

**Template Variables** (for README):
| Variable | Description | Required |
|----------|-------------|----------|
| `{{product_name}}` | Product/project name | Yes |
| `{{tagline}}` | One-line description | Yes |
| `{{problem}}` | Problem definition | Yes |
| `{{solution}}` | Proposed solution | Yes |
| `{{target_audience}}` | Target user description | Yes |
| `{{hackathon_scope}}` | MVP/hackathon scope | Yes |
| `{{success_criteria}}` | Measurable success criteria | Yes |
| `{{features}}` | Key features list | Yes |
| `{{evidence}}` | Market evidence | Yes |
| `{{risks}}` | Risks and challenges | Yes |
| `{{next_steps}}` | Recommended next steps | Yes |
| `{{confidence_score}}` | Analysis confidence | Yes |
| `{{original_proposal_id}}` | Reference to original (refined only) | Conditional |

---

### 6. Refined Proposal Output

**Decision**: Write to `output/refined-{original_id}-{timestamp}.md` with JSON sidecar

**Rationale**:
- Preserves original report intact (FR-012)
- Clear naming convention for traceability
- Follows existing JSON sidecar pattern from renderer.py

**File Naming**:
```
output/
├── report-2026-01-16_13-59-08.md      # Original report
├── report-2026-01-16_13-59-08.json    # Original JSON sidecar
├── refined-prop_abc123-2026-01-16_14-30-00.md   # Refined proposal
└── refined-prop_abc123-2026-01-16_14-30-00.json # Refined JSON sidecar
```

**Referential ID Format**:
- Include in proposal metadata: `original_proposal_id: prop_abc123`
- Include in template: `*Original Proposal: {{original_proposal_id}}*`
- Include in JSON sidecar: `"original_proposal_id": "prop_abc123"`

---

## Summary

All research topics resolved. No NEEDS CLARIFICATION remaining.

| Topic | Decision | Confidence |
|-------|----------|------------|
| Perplexity API | Official SDK with sonar-pro model | High |
| Mock AI | Dependency injection + fixtures | High |
| Rate Limiting | Tenacity with exponential backoff | High |
| Progress Display | Rich live updates | High |
| Template Updates | Add 5 required sections | High |
| Refined Output | Separate file with referential ID | High |
