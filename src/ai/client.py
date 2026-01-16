"""Anthropic Claude API client wrapper."""

import json
from typing import Any, Optional, Protocol

from anthropic import Anthropic, APIError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from ..config import AnalysisConfig, EnvSettings
from ..storage.database import Database
from ..storage.models import AnalysisCache, AnalysisStage


class AIClientProtocol(Protocol):
    """Protocol for AI client implementations.

    Allows for dependency injection of mock clients in tests.
    """

    def call_claude(
        self,
        prompt: str,
        system: Optional[str] = None,
        stage: Optional[AnalysisStage] = None,
        input_data: Optional[Any] = None,
        use_cache: bool = True,
        max_tokens: int = 4096,
    ) -> tuple[str, int, bool]:
        """Call Claude API with optional caching.

        Returns:
            Tuple of (response text, tokens used, was_cached).
        """
        ...

    def call_with_json_response(
        self,
        prompt: str,
        system: Optional[str] = None,
        stage: Optional[AnalysisStage] = None,
        input_data: Optional[Any] = None,
        use_cache: bool = True,
        max_tokens: int = 4096,
        max_retries: int = 2,
    ) -> tuple[dict[str, Any], int, bool]:
        """Call Claude expecting JSON response.

        Returns:
            Tuple of (parsed JSON dict, tokens used, was_cached).
        """
        ...

    def get_total_tokens(self) -> int:
        """Get total tokens used in this session."""
        ...

    def reset_token_count(self) -> None:
        """Reset token counter."""
        ...


class AIError(Exception):
    """AI-related error."""

    pass


class AIClient:
    """Wrapper for Anthropic Claude API with caching.

    Provides:
    - API call with model selection
    - Token tracking
    - Response caching via database
    - Retry with exponential backoff (FR-021)
    - Response validation with retry (FR-023)
    """

    def __init__(
        self,
        env: EnvSettings,
        config: AnalysisConfig,
        db: Database,
    ):
        """Initialize AI client.

        Args:
            env: Environment settings with API key.
            config: Analysis configuration.
            db: Database for caching.
        """
        if not env.anthropic_api_key:
            raise AIError("ANTHROPIC_API_KEY is not set")

        self.client = Anthropic(api_key=env.anthropic_api_key)
        self.config = config
        self.db = db
        self.total_tokens = 0

    @retry(
        retry=retry_if_exception_type((APIError, ConnectionError, TimeoutError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1, max=30, jitter=5),
        reraise=True,
    )
    def _call_api(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 4096,
    ) -> tuple[str, int]:
        """Make API call to Claude.

        Args:
            prompt: User prompt.
            system: Optional system prompt.
            max_tokens: Maximum tokens in response.

        Returns:
            Tuple of (response text, tokens used).
        """
        messages = [{"role": "user", "content": prompt}]

        kwargs = {
            "model": self.config.model,
            "max_tokens": max_tokens,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        response = self.client.messages.create(**kwargs)

        # Extract text from response
        text = ""
        for block in response.content:
            if hasattr(block, "text"):
                text += block.text

        # Track tokens
        tokens = response.usage.input_tokens + response.usage.output_tokens
        self.total_tokens += tokens

        # Record API usage for observability
        self.db.record_api_usage(
            api_name="anthropic",
            call_type="messages",
            tokens_used=tokens,
        )

        return text, tokens

    def call_claude(
        self,
        prompt: str,
        system: Optional[str] = None,
        stage: Optional[AnalysisStage] = None,
        input_data: Optional[Any] = None,
        use_cache: bool = True,
        max_tokens: int = 4096,
    ) -> tuple[str, int, bool]:
        """Call Claude API with optional caching.

        Args:
            prompt: User prompt.
            system: Optional system prompt.
            stage: Pipeline stage for caching.
            input_data: Input data for cache key.
            use_cache: Whether to use/store cache.
            max_tokens: Maximum tokens in response.

        Returns:
            Tuple of (response text, tokens used, was_cached).
        """
        # Check cache first
        if use_cache and stage and input_data:
            input_hash = self.db.compute_hash(input_data)
            cached = self.db.get_cached_analysis(stage, input_hash)
            if cached:
                # Return cached response
                return cached.output.get("text", ""), 0, True

        # Make API call
        try:
            response_text, tokens = self._call_api(prompt, system, max_tokens)
        except APIError as e:
            raise AIError(f"Claude API error: {e}")
        except Exception as e:
            raise AIError(f"Failed to call Claude: {e}")

        # Store in cache
        if use_cache and stage and input_data:
            input_hash = self.db.compute_hash(input_data)
            cache_entry = AnalysisCache(
                stage=stage,
                input_hash=input_hash,
                output={"text": response_text},
                model_used=self.config.model,
                tokens_used=tokens,
            )
            self.db.store_cached_analysis(cache_entry)

        return response_text, tokens, False

    def call_with_json_response(
        self,
        prompt: str,
        system: Optional[str] = None,
        stage: Optional[AnalysisStage] = None,
        input_data: Optional[Any] = None,
        use_cache: bool = True,
        max_tokens: int = 4096,
        max_retries: int = 2,
    ) -> tuple[dict[str, Any], int, bool]:
        """Call Claude expecting JSON response with validation and retry.

        Args:
            prompt: User prompt (should request JSON output).
            system: Optional system prompt.
            stage: Pipeline stage for caching.
            input_data: Input data for cache key.
            use_cache: Whether to use/store cache.
            max_tokens: Maximum tokens in response.
            max_retries: Max retries for invalid JSON (FR-023).

        Returns:
            Tuple of (parsed JSON dict, tokens used, was_cached).
        """
        total_tokens = 0

        for attempt in range(max_retries + 1):
            text, tokens, was_cached = self.call_claude(
                prompt=prompt,
                system=system,
                stage=stage if attempt == 0 else None,  # Only cache first attempt
                input_data=input_data if attempt == 0 else None,
                use_cache=use_cache and attempt == 0,
                max_tokens=max_tokens,
            )
            total_tokens += tokens

            # Try to parse JSON
            try:
                # Extract JSON from response (handle markdown code blocks)
                json_text = text.strip()
                if json_text.startswith("```"):
                    # Remove markdown code block
                    lines = json_text.split("\n")
                    json_lines = []
                    in_block = False
                    for line in lines:
                        if line.startswith("```"):
                            in_block = not in_block
                            continue
                        if in_block or not line.startswith("```"):
                            json_lines.append(line)
                    json_text = "\n".join(json_lines)

                # Handle case where JSON might be embedded in text
                if not json_text.startswith("{") and not json_text.startswith("["):
                    # Try to find JSON in response
                    start_brace = json_text.find("{")
                    start_bracket = json_text.find("[")
                    start = -1
                    if start_brace >= 0 and (start_bracket < 0 or start_brace < start_bracket):
                        start = start_brace
                    elif start_bracket >= 0:
                        start = start_bracket

                    if start >= 0:
                        json_text = json_text[start:]

                result = json.loads(json_text)

                # Cache successful parse
                if use_cache and stage and input_data and not was_cached:
                    input_hash = self.db.compute_hash(input_data)
                    cache_entry = AnalysisCache(
                        stage=stage,
                        input_hash=input_hash,
                        output=result,
                        model_used=self.config.model,
                        tokens_used=total_tokens,
                    )
                    self.db.store_cached_analysis(cache_entry)

                return result, total_tokens, was_cached

            except json.JSONDecodeError:
                if attempt < max_retries:
                    # Retry with clearer prompt (FR-023)
                    prompt = f"""The previous response was not valid JSON.

Please respond ONLY with valid JSON, no other text. Do not include markdown code blocks.

Original request:
{prompt}"""
                    continue
                else:
                    raise AIError(f"Failed to get valid JSON after {max_retries + 1} attempts")

        raise AIError("Unexpected error in JSON response parsing")

    def get_total_tokens(self) -> int:
        """Get total tokens used in this session."""
        return self.total_tokens

    def reset_token_count(self) -> None:
        """Reset token counter."""
        self.total_tokens = 0


class MockAIClient:
    """Mock AI client for testing.

    Returns deterministic responses without making API calls.
    Implements AIClientProtocol for dependency injection.
    """

    def __init__(
        self,
        responses: Optional[dict[str, dict[str, Any]]] = None,
        text_responses: Optional[dict[str, str]] = None,
    ):
        """Initialize mock client.

        Args:
            responses: Mapping of stage names to JSON responses.
            text_responses: Mapping of prompt keywords to text responses.
        """
        self.responses = responses or {}
        self.text_responses = text_responses or {}
        self.calls: list[dict[str, Any]] = []
        self.total_tokens = 0

    def call_claude(
        self,
        prompt: str,
        system: Optional[str] = None,
        stage: Optional[AnalysisStage] = None,
        input_data: Optional[Any] = None,
        use_cache: bool = True,
        max_tokens: int = 4096,
    ) -> tuple[str, int, bool]:
        """Return mock text response.

        Args:
            prompt: User prompt.
            system: Optional system prompt.
            stage: Pipeline stage.
            input_data: Input data (for logging).
            use_cache: Whether to use cache (ignored in mock).
            max_tokens: Maximum tokens (ignored in mock).

        Returns:
            Tuple of (response text, tokens used, was_cached).
        """
        self.calls.append({
            "method": "call_claude",
            "prompt": prompt,
            "system": system,
            "stage": stage.value if stage else None,
        })

        # Check for matching text response
        for keyword, response in self.text_responses.items():
            if keyword.lower() in prompt.lower():
                return response, 0, True

        # Return stage-based response if available
        if stage and stage.value in self.responses:
            return json.dumps(self.responses[stage.value]), 0, True

        # Default mock response
        return "Mock response for testing.", 0, True

    def call_with_json_response(
        self,
        prompt: str,
        system: Optional[str] = None,
        stage: Optional[AnalysisStage] = None,
        input_data: Optional[Any] = None,
        use_cache: bool = True,
        max_tokens: int = 4096,
        max_retries: int = 2,
    ) -> tuple[dict[str, Any], int, bool]:
        """Return mock JSON response.

        Args:
            prompt: User prompt.
            system: Optional system prompt.
            stage: Pipeline stage.
            input_data: Input data (for logging).
            use_cache: Whether to use cache (ignored in mock).
            max_tokens: Maximum tokens (ignored in mock).
            max_retries: Max retries (ignored in mock).

        Returns:
            Tuple of (parsed JSON dict, tokens used, was_cached).
        """
        self.calls.append({
            "method": "call_with_json_response",
            "prompt": prompt,
            "system": system,
            "stage": stage.value if stage else None,
        })

        # Return stage-based response if available
        if stage and stage.value in self.responses:
            return self.responses[stage.value], 0, True

        # Default mock responses based on stage
        default_responses = {
            "summarize": {
                "themes": [
                    {"name": "Test Theme", "description": "A test theme", "count": 5}
                ],
                "summary": "Mock summary for testing.",
            },
            "cross_reference": {
                "patterns": [
                    {"pattern": "Test Pattern", "sources": ["reddit", "hackernews"]}
                ],
                "insights": "Mock cross-reference insights.",
            },
            "validate": {
                "validated_claims": [
                    {"claim": "Test claim", "confidence": 0.8, "evidence": ["source1"]}
                ],
            },
            "gaps": {
                "gaps": [
                    {
                        "gap_id": "gap_001",
                        "description": "Test market gap",
                        "demand_signal": "high",
                        "competitive_landscape": "Few competitors",
                        "evidence": {"reddit": ["source1"]},
                    }
                ],
            },
            "proposal": {
                "proposals": [
                    {
                        "proposal_id": "prop_001",
                        "gap_id": "gap_001",
                        "product_name": "TestProduct",
                        "tagline": "A test product",
                        "problem_statement": "Test problem",
                        "solution_approach": "Test solution",
                        "target_audience": {"primary": "Developers"},
                        "hackathon_scope": "MVP with core features",
                        "success_criteria": ["100 users", "80% satisfaction"],
                        "key_features": ["Feature 1", "Feature 2"],
                        "risks": ["Risk 1"],
                        "next_steps": ["Step 1"],
                        "confidence_score": 0.85,
                    }
                ],
            },
            "refine": {
                # For generate_search_queries
                "queries": [
                    "market size for test product",
                    "user needs for test solution",
                    "competitors in test space",
                ],
                # For analyze_search_results / AnalyzeStage
                "market_data": ["Market is estimated at $10 billion"],
                "user_needs": ["Users want simpler solutions"],
                "competition": ["Few direct competitors exist"],
                "trends": ["Growing demand in this space"],
                "themes": {
                    "market_growth": ["Market growing 15% annually"],
                    "user_needs": ["Users want simplicity"],
                },
                "key_patterns": [
                    {"pattern": "Growing market", "evidence_count": 3, "sources": ["fact1"]},
                ],
                "idea_support_score": 0.75,
                # For ConcludeStage - form_conclusions
                "conclusions": [
                    {
                        "conclusion_id": "conc_001",
                        "statement": "Market opportunity exists in this space",
                        "supporting_evidence": ["Market is $10B", "Growing 15% annually"],
                        "confidence": "low",
                        "category": "market_opportunity",
                    },
                    {
                        "conclusion_id": "conc_002",
                        "statement": "Users want simpler solutions",
                        "supporting_evidence": ["Users report complexity issues"],
                        "confidence": "low",
                        "category": "user_validation",
                    },
                ],
                "idea_alignment": {
                    "score": 0.75,
                    "supporting_conclusions": ["conc_001"],
                    "contradicting_conclusions": [],
                },
                # For VerifyStage - verification_queries
                "verification_queries": [
                    {
                        "conclusion_id": "conc_001",
                        "confirming_query": "market opportunity evidence",
                        "challenging_query": "market saturation concerns",
                    },
                ],
                # For generate_refined_proposal
                "problem_statement": "Refined test problem with market context",
                "solution_approach": "Refined test solution with competitive positioning",
                "target_audience": {"primary": "Developers", "secondary": "Teams"},
                "hackathon_scope": "Enhanced MVP with web search insights",
                "success_criteria": ["200 users", "85% satisfaction"],
                "key_evidence": ["Web search fact 1", "Web search fact 2"],
            },
        }

        if stage and stage.value in default_responses:
            return default_responses[stage.value], 0, True

        # Fallback
        return {"status": "mock", "message": "Default mock response"}, 0, True

    def get_total_tokens(self) -> int:
        """Get total tokens used (always 0 for mock)."""
        return self.total_tokens

    def reset_token_count(self) -> None:
        """Reset token counter (no-op for mock)."""
        self.total_tokens = 0
