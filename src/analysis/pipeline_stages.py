"""Pipeline stage implementations for enhanced refinement workflow.

This module implements the 5-stage refinement pipeline:
1. RESEARCH: Initial web search data gathering
2. ANALYZE: Pattern identification and theme extraction
3. CONCLUDE: Hypothesis formation from analysis
4. VERIFY: Conclusion validation via targeted searches
5. OUTPUT: Final proposal generation
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from ..ai.client import AIClientProtocol
from ..ai.prompts import (
    ANALYZE_THEMES_PROMPT,
    FORM_CONCLUSIONS_PROMPT,
    VERIFICATION_QUERIES_PROMPT,
)
from ..scrapers.perplexity import PerplexityClientProtocol
from ..storage.models import (
    AnalysisStage,
    Conclusion,
    ConfidenceLevel,
    PipelineStage,
    PipelineState,
    ProductProposal,
    ProgressEvent,
    ProgressStatus,
    VerificationResult,
    WebSearchResult,
)

# Type alias for progress callback
ProgressCallback = Callable[[ProgressEvent], None]


class PipelineStageError(Exception):
    """Error during pipeline stage execution."""

    pass


def create_initial_state(
    proposal: ProductProposal,
    user_idea: Optional[str] = None,
    is_quick_mode: bool = False,
    original_report_path: Optional[str] = None,
) -> PipelineState:
    """Create initial pipeline state from a proposal.

    Args:
        proposal: The original proposal to refine.
        user_idea: Optional user-provided idea direction.
        is_quick_mode: Whether to skip Analyze and Verify stages.
        original_report_path: Path to the original report file.

    Returns:
        New PipelineState initialized for the pipeline.
    """
    state_id = f"state_{uuid.uuid4().hex[:12]}"

    skipped_stages = []
    if is_quick_mode:
        skipped_stages = [PipelineStage.ANALYZE, PipelineStage.VERIFY]

    return PipelineState(
        state_id=state_id,
        original_proposal_id=proposal.proposal_id,
        user_idea=user_idea,
        current_stage=PipelineStage.RESEARCH,
        completed_stages=[],
        is_quick_mode=is_quick_mode,
        skipped_stages=skipped_stages,
        original_report_path=original_report_path,
    )


def save_state(state: PipelineState, output_dir: Path) -> Path:
    """Save pipeline state to JSON file.

    Args:
        state: The pipeline state to save.
        output_dir: Directory to save the state file.

    Returns:
        Path to the saved state file.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Build state file path
    state_path = output_dir / f"refined-{state.original_proposal_id}.state.json"

    # Build JSON structure per data-model.md
    state_data = {
        "schema_version": "1.0",
        "state_id": state.state_id,
        "original_proposal_id": state.original_proposal_id,
        "user_idea": state.user_idea,
        "current_stage": state.current_stage.value,
        "completed_stages": [s.value for s in state.completed_stages],
        "is_quick_mode": state.is_quick_mode,
        "skipped_stages": [s.value for s in state.skipped_stages],
        "data": {
            "research_results": [r.model_dump() for r in state.research_results],
            "analysis_themes": state.analysis_themes,
            "conclusions": [c.model_dump() for c in state.conclusions],
            "verification_results": [v.model_dump() for v in state.verification_results],
        },
        "metadata": {
            "created_at": state.created_at.isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "original_report_path": state.original_report_path,
        },
    }

    # Atomic write using temp file
    import tempfile

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, dir=output_dir
    ) as tmp:
        json.dump(state_data, tmp, indent=2, default=str)
        tmp_path = Path(tmp.name)

    tmp_path.rename(state_path)
    return state_path


def load_state(state_path: Path) -> PipelineState:
    """Load pipeline state from JSON file.

    Args:
        state_path: Path to the state file.

    Returns:
        Loaded PipelineState.

    Raises:
        PipelineStageError: If file not found or invalid.
    """
    if not state_path.exists():
        raise PipelineStageError(f"State file not found: {state_path}")

    with open(state_path) as f:
        data = json.load(f)

    # Validate schema version
    if data.get("schema_version") != "1.0":
        raise PipelineStageError(
            f"Incompatible state file version: {data.get('schema_version')}"
        )

    # Rebuild state
    state = PipelineState(
        state_id=data["state_id"],
        original_proposal_id=data["original_proposal_id"],
        user_idea=data.get("user_idea"),
        current_stage=PipelineStage(data["current_stage"]),
        completed_stages=[PipelineStage(s) for s in data.get("completed_stages", [])],
        is_quick_mode=data.get("is_quick_mode", False),
        skipped_stages=[PipelineStage(s) for s in data.get("skipped_stages", [])],
        original_report_path=data.get("metadata", {}).get("original_report_path"),
    )

    # Rebuild data objects
    state_data = data.get("data", {})

    if state_data.get("research_results"):
        state.research_results = [
            WebSearchResult(**r) for r in state_data["research_results"]
        ]

    if state_data.get("analysis_themes"):
        state.analysis_themes = state_data["analysis_themes"]

    if state_data.get("conclusions"):
        state.conclusions = [Conclusion(**c) for c in state_data["conclusions"]]

    if state_data.get("verification_results"):
        state.verification_results = [
            VerificationResult(**v) for v in state_data["verification_results"]
        ]

    # Restore timestamps
    metadata = data.get("metadata", {})
    if metadata.get("created_at"):
        state.created_at = datetime.fromisoformat(metadata["created_at"])
    if metadata.get("updated_at"):
        state.updated_at = datetime.fromisoformat(metadata["updated_at"])

    return state


def calculate_confidence(
    verification_succeeded: bool,
    confirming_count: int,
    contradicting_count: int,
) -> ConfidenceLevel:
    """Calculate confidence level based on verification results.

    Rules per research.md:
    - HIGH: verification_succeeded AND contradiction_count == 0
    - MEDIUM: verification_succeeded AND contradiction_count > 0
             OR verification_failed AND evidence_count > 0
    - LOW: verification_failed AND (evidence_count == 0 OR contradiction_count > evidence_count)

    Args:
        verification_succeeded: Whether the verification search succeeded.
        confirming_count: Number of confirming facts found.
        contradicting_count: Number of contradicting facts found.

    Returns:
        Calculated ConfidenceLevel.
    """
    if verification_succeeded and contradicting_count == 0 and confirming_count > 0:
        return ConfidenceLevel.HIGH
    elif verification_succeeded and contradicting_count > 0:
        return ConfidenceLevel.MEDIUM
    elif not verification_succeeded and confirming_count > 0:
        return ConfidenceLevel.MEDIUM
    else:
        return ConfidenceLevel.LOW


class ResearchStage:
    """RESEARCH stage: Initial web search data gathering."""

    def __init__(
        self,
        perplexity_client: PerplexityClientProtocol,
        ai_client: AIClientProtocol,
    ):
        self.perplexity_client = perplexity_client
        self.ai_client = ai_client

    def execute(
        self,
        state: PipelineState,
        proposal: ProductProposal,
        num_queries: int = 3,
        on_progress: Optional[ProgressCallback] = None,
    ) -> PipelineState:
        """Execute the research stage.

        Args:
            state: Current pipeline state.
            proposal: Original proposal being refined.
            num_queries: Number of search queries to generate.
            on_progress: Optional progress callback.

        Returns:
            Updated pipeline state with research results.
        """
        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.RESEARCH.value,
                    status=ProgressStatus.STARTED,
                    message="Gathering market data...",
                    current=0,
                    total=num_queries,
                )
            )

        # Generate search queries incorporating user idea if provided
        queries = self._generate_queries(proposal, state.user_idea, num_queries)

        # Perform searches
        results = []
        for i, query in enumerate(queries):
            if on_progress:
                on_progress(
                    ProgressEvent(
                        source=None,
                        stage=PipelineStage.RESEARCH.value,
                        status=ProgressStatus.IN_PROGRESS,
                        message=f"Query {i + 1}/{len(queries)}: {query[:50]}...",
                        current=i,
                        total=len(queries),
                        item_title=query,
                    )
                )

            try:
                result = self.perplexity_client.search(query)
                results.append(result)
            except Exception as e:
                results.append(
                    WebSearchResult(
                        query=query,
                        response_text=f"Search failed: {e}",
                        citations=[],
                        extracted_facts=[],
                        relevance_score=0.0,
                    )
                )

        # Update state
        state.research_results = results
        state.completed_stages.append(PipelineStage.RESEARCH)
        state.current_stage = PipelineStage.ANALYZE
        state.updated_at = datetime.utcnow()

        if on_progress:
            facts_count = sum(len(r.extracted_facts) for r in results)
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.RESEARCH.value,
                    status=ProgressStatus.COMPLETED,
                    message=f"Found {facts_count} relevant facts",
                    current=len(queries),
                    total=len(queries),
                )
            )

        return state

    def _generate_queries(
        self,
        proposal: ProductProposal,
        user_idea: Optional[str],
        num_queries: int,
    ) -> list[str]:
        """Generate search queries from proposal and optional user idea."""
        # Build prompt context
        idea_context = ""
        if user_idea:
            idea_context = f"\nUser's specific product idea direction: {user_idea}"

        prompt = f"""Generate {num_queries} web search queries to validate and enhance this product proposal.

Product Proposal:
- Problem: {proposal.problem_statement}
- Solution: {proposal.solution_approach}
- Target Users: {json.dumps(proposal.target_audience) if proposal.target_audience else 'Not specified'}
{idea_context}

Generate search queries that would help find:
1. Market size and growth data
2. Competitor analysis
3. User needs validation
4. Industry trends

{'5. Evidence specifically related to the user idea direction' if user_idea else ''}

Respond with a JSON object:
{{
  "queries": [
    "search query 1",
    "search query 2",
    "search query 3"
  ]
}}

Each query should be specific and likely to return useful market research data."""

        try:
            result, _, _ = self.ai_client.call_with_json_response(
                prompt=prompt,
                stage=AnalysisStage.REFINE,
            )
            queries = result.get("queries", [])
            if queries:
                return queries[:num_queries]
        except Exception:
            pass

        # Fallback to basic query generation
        base_topic = proposal.problem_statement[:100].replace(".", "").replace(",", "").strip()
        fallback_queries = [
            f"{base_topic} market size",
            f"{base_topic} user needs research",
            f"{base_topic} competitors analysis",
        ]
        if user_idea:
            fallback_queries.append(f"{user_idea[:50]} market validation")

        return fallback_queries[:num_queries]


class AnalyzeStage:
    """ANALYZE stage: Pattern identification and theme extraction."""

    def __init__(self, ai_client: AIClientProtocol):
        self.ai_client = ai_client

    def execute(
        self,
        state: PipelineState,
        on_progress: Optional[ProgressCallback] = None,
    ) -> PipelineState:
        """Execute the analyze stage.

        Args:
            state: Current pipeline state with research results.
            on_progress: Optional progress callback.

        Returns:
            Updated pipeline state with analysis themes.
        """
        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.ANALYZE.value,
                    status=ProgressStatus.STARTED,
                    message="Identifying patterns...",
                    current=0,
                    total=1,
                )
            )

        # Gather all facts from research results
        all_facts = []
        for result in state.research_results:
            all_facts.extend(result.extracted_facts)
            # Also extract from response text if no facts were extracted
            if not result.extracted_facts and result.response_text:
                sentences = result.response_text.split(".")
                for sentence in sentences:
                    if any(char.isdigit() for char in sentence) or "%" in sentence:
                        cleaned = sentence.strip()
                        if len(cleaned) > 20:
                            all_facts.append(cleaned + ".")

        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.ANALYZE.value,
                    status=ProgressStatus.IN_PROGRESS,
                    message=f"Extracting themes from {len(all_facts)} facts",
                    current=0,
                    total=1,
                )
            )

        # Use AI to analyze themes
        prompt = ANALYZE_THEMES_PROMPT.format(
            focus_context="Focus on developer tools and technical products.",
            research_data=json.dumps(all_facts[:30], indent=2),
            user_idea=state.user_idea or "No specific idea direction provided.",
        )

        try:
            result, _, _ = self.ai_client.call_with_json_response(
                prompt=prompt,
                stage=AnalysisStage.REFINE,
            )

            themes = result.get("themes", {})
            if themes:
                state.analysis_themes = themes
            else:
                # Fallback categorization
                state.analysis_themes = {"facts": all_facts[:10]}

        except Exception:
            state.analysis_themes = {"facts": all_facts[:10]}

        # Update state
        state.completed_stages.append(PipelineStage.ANALYZE)
        state.current_stage = PipelineStage.CONCLUDE
        state.updated_at = datetime.utcnow()

        if on_progress:
            theme_count = len(state.analysis_themes)
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.ANALYZE.value,
                    status=ProgressStatus.COMPLETED,
                    message=f"Identified {theme_count} themes: {', '.join(state.analysis_themes.keys())}",
                    current=1,
                    total=1,
                )
            )

        return state


class ConcludeStage:
    """CONCLUDE stage: Hypothesis formation from analysis."""

    def __init__(self, ai_client: AIClientProtocol):
        self.ai_client = ai_client

    def execute(
        self,
        state: PipelineState,
        proposal: ProductProposal,
        on_progress: Optional[ProgressCallback] = None,
    ) -> PipelineState:
        """Execute the conclude stage.

        Args:
            state: Current pipeline state with analysis themes.
            proposal: Original proposal being refined.
            on_progress: Optional progress callback.

        Returns:
            Updated pipeline state with conclusions.
        """
        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.CONCLUDE.value,
                    status=ProgressStatus.STARTED,
                    message="Forming hypotheses...",
                    current=0,
                    total=1,
                )
            )

        # Build context for conclusion formation
        themes_text = json.dumps(state.analysis_themes, indent=2)

        # Gather patterns if analyze stage was run
        patterns = []
        if state.analysis_themes:
            for category, facts in state.analysis_themes.items():
                if facts:
                    patterns.append({
                        "pattern": f"Evidence in {category}",
                        "evidence_count": len(facts),
                        "sources": facts[:3],
                    })

        prompt = FORM_CONCLUSIONS_PROMPT.format(
            focus_context="Focus on developer tools and technical products.",
            themes=themes_text,
            patterns=json.dumps(patterns, indent=2),
            user_idea=state.user_idea or "No specific idea direction provided.",
            proposal_context=f"Problem: {proposal.problem_statement}\nSolution: {proposal.solution_approach}",
        )

        try:
            result, _, _ = self.ai_client.call_with_json_response(
                prompt=prompt,
                stage=AnalysisStage.REFINE,
            )

            conclusions_data = result.get("conclusions", [])
            conclusions = []
            for i, c in enumerate(conclusions_data[:5]):  # Max 5 conclusions
                conclusions.append(
                    Conclusion(
                        conclusion_id=c.get("conclusion_id", f"conc_{i+1:03d}"),
                        statement=c.get("statement", ""),
                        supporting_evidence=c.get("supporting_evidence", []),
                        confidence=ConfidenceLevel.LOW,  # Will be updated after verification
                        verification_status="pending",
                    )
                )

            state.conclusions = conclusions

        except Exception:
            # Create minimal conclusion based on research
            state.conclusions = [
                Conclusion(
                    conclusion_id="conc_001",
                    statement="Market opportunity exists based on research data",
                    supporting_evidence=list(state.analysis_themes.get("facts", []))[:3],
                    confidence=ConfidenceLevel.LOW,
                    verification_status="pending",
                )
            ]

        # Update state
        state.completed_stages.append(PipelineStage.CONCLUDE)
        state.current_stage = PipelineStage.VERIFY
        state.updated_at = datetime.utcnow()

        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.CONCLUDE.value,
                    status=ProgressStatus.COMPLETED,
                    message=f"Formed {len(state.conclusions)} conclusions",
                    current=1,
                    total=1,
                )
            )

        return state


class VerifyStage:
    """VERIFY stage: Conclusion validation via targeted searches."""

    def __init__(
        self,
        perplexity_client: PerplexityClientProtocol,
        ai_client: AIClientProtocol,
        max_verification_searches: int = 3,
    ):
        self.perplexity_client = perplexity_client
        self.ai_client = ai_client
        self.max_verification_searches = max_verification_searches

    def execute(
        self,
        state: PipelineState,
        on_progress: Optional[ProgressCallback] = None,
    ) -> PipelineState:
        """Execute the verify stage.

        Args:
            state: Current pipeline state with conclusions.
            on_progress: Optional progress callback.

        Returns:
            Updated pipeline state with verification results.
        """
        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.VERIFY.value,
                    status=ProgressStatus.STARTED,
                    message="Validating conclusions...",
                    current=0,
                    total=len(state.conclusions),
                )
            )

        # Limit conclusions to verify
        conclusions_to_verify = state.conclusions[: self.max_verification_searches]

        # Generate verification queries
        verification_queries = self._generate_verification_queries(conclusions_to_verify)

        # Perform verification searches and update conclusions
        verification_results = []
        for i, (conclusion, queries) in enumerate(
            zip(conclusions_to_verify, verification_queries)
        ):
            if on_progress:
                on_progress(
                    ProgressEvent(
                        source=None,
                        stage=PipelineStage.VERIFY.value,
                        status=ProgressStatus.IN_PROGRESS,
                        message=f'Verifying: "{conclusion.statement[:50]}..."',
                        current=i,
                        total=len(conclusions_to_verify),
                        item_title=conclusion.statement,
                    )
                )

            result = self._verify_conclusion(conclusion, queries)
            verification_results.append(result)

            # Update conclusion based on verification
            conclusion.verification_queries = [queries.get("confirming_query", ""), queries.get("challenging_query", "")]
            conclusion.verification_status = (
                "verified"
                if result.confirming_facts and not result.contradicting_facts
                else "contradicted"
                if result.contradicting_facts
                else "unverified"
            )
            conclusion.contradicting_evidence = result.contradicting_facts
            conclusion.confidence = calculate_confidence(
                result.search_succeeded,
                len(result.confirming_facts),
                len(result.contradicting_facts),
            )

        state.verification_results = verification_results

        # Update state
        state.completed_stages.append(PipelineStage.VERIFY)
        state.current_stage = PipelineStage.OUTPUT
        state.updated_at = datetime.utcnow()

        if on_progress:
            verified_count = sum(
                1 for c in conclusions_to_verify if c.verification_status == "verified"
            )
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.VERIFY.value,
                    status=ProgressStatus.COMPLETED,
                    message=f"Verified {verified_count}/{len(conclusions_to_verify)} conclusions",
                    current=len(conclusions_to_verify),
                    total=len(conclusions_to_verify),
                )
            )

        return state

    def _generate_verification_queries(
        self, conclusions: list[Conclusion]
    ) -> list[dict[str, str]]:
        """Generate verification queries for conclusions."""
        conclusions_text = json.dumps(
            [{"conclusion_id": c.conclusion_id, "statement": c.statement} for c in conclusions],
            indent=2,
        )

        prompt = VERIFICATION_QUERIES_PROMPT.format(conclusions=conclusions_text)

        try:
            result, _, _ = self.ai_client.call_with_json_response(
                prompt=prompt,
                stage=AnalysisStage.REFINE,
            )

            queries = result.get("verification_queries", [])
            if queries:
                return queries

        except Exception:
            pass

        # Fallback to simple queries
        return [
            {
                "conclusion_id": c.conclusion_id,
                "confirming_query": f"{c.statement[:50]} evidence",
                "challenging_query": f"{c.statement[:50]} counterargument",
            }
            for c in conclusions
        ]

    def _verify_conclusion(
        self, conclusion: Conclusion, queries: dict[str, str]
    ) -> VerificationResult:
        """Verify a single conclusion with search queries."""
        confirming_facts = []
        contradicting_facts = []
        search_succeeded = True

        # Run confirming query
        confirming_query = queries.get("confirming_query", "")
        if confirming_query:
            try:
                result = self.perplexity_client.search(confirming_query)
                confirming_facts.extend(result.extracted_facts)
            except Exception:
                search_succeeded = False

        # Run challenging query
        challenging_query = queries.get("challenging_query", "")
        if challenging_query:
            try:
                result = self.perplexity_client.search(challenging_query)
                # Challenging results that confirm alternatives are contradicting
                contradicting_facts.extend(result.extracted_facts)
            except Exception:
                pass  # Challenging query failure is less critical

        return VerificationResult(
            conclusion_id=conclusion.conclusion_id,
            query=confirming_query,
            confirming_facts=confirming_facts,
            contradicting_facts=contradicting_facts,
            search_succeeded=search_succeeded,
        )


class OutputStage:
    """OUTPUT stage: Final proposal generation."""

    def __init__(self, ai_client: AIClientProtocol):
        self.ai_client = ai_client

    def execute(
        self,
        state: PipelineState,
        proposal: ProductProposal,
        on_progress: Optional[ProgressCallback] = None,
    ) -> ProductProposal:
        """Execute the output stage.

        Args:
            state: Current pipeline state with all accumulated data.
            proposal: Original proposal being refined.
            on_progress: Optional progress callback.

        Returns:
            Refined ProductProposal.
        """
        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.OUTPUT.value,
                    status=ProgressStatus.STARTED,
                    message="Generating refined proposal...",
                    current=0,
                    total=1,
                )
            )

        # Gather all evidence
        all_evidence = []
        all_citations = []
        for result in state.research_results:
            all_evidence.extend(result.extracted_facts)
            all_citations.extend(result.citations)

        # Calculate overall confidence
        overall_confidence = self._calculate_overall_confidence(state.conclusions)

        # Calculate idea alignment score
        idea_alignment = self._calculate_idea_alignment(state, proposal)

        # Generate refined proposal using AI
        prompt = f"""Refine this product proposal using the additional market research data.

Original Proposal:
- Problem: {proposal.problem_statement}
- Solution: {proposal.solution_approach}
- Target Audience: {json.dumps(proposal.target_audience)}
- Hackathon Scope: {proposal.hackathon_scope}
- Success Criteria: {json.dumps(proposal.success_criteria)}

User's Idea Direction: {state.user_idea or 'Not specified'}

Verified Conclusions:
{json.dumps([{"statement": c.statement, "confidence": c.confidence.value, "status": c.verification_status} for c in state.conclusions], indent=2)}

Additional Market Research:
{json.dumps(all_evidence[:15], indent=2)}

Sources:
{json.dumps(all_citations[:10], indent=2)}

Create a refined proposal that:
1. Strengthens the problem statement with market data
2. Validates or adjusts the target audience
3. Updates success criteria based on industry benchmarks
4. Incorporates relevant market insights
5. {'Aligns with the user idea direction' if state.user_idea else 'Focuses on strongest evidence'}

Respond with a JSON object:
{{
  "problem_statement": "refined problem statement with market context",
  "solution_approach": "refined solution approach",
  "target_audience": {{
    "primary": "main user segment with market validation",
    "secondary": "secondary segment"
  }},
  "hackathon_scope": "MVP scope for hackathon",
  "success_criteria": ["criterion 1 with benchmark", "criterion 2"],
  "key_evidence": ["most important market evidence points"]
}}"""

        try:
            result, _, _ = self.ai_client.call_with_json_response(
                prompt=prompt,
                stage=AnalysisStage.REFINE,
            )

            refined = ProductProposal(
                proposal_id=f"{proposal.proposal_id}_refined",
                gap_id=proposal.gap_id,
                problem_statement=result.get("problem_statement", proposal.problem_statement),
                solution_approach=result.get("solution_approach", proposal.solution_approach),
                target_audience=result.get("target_audience", proposal.target_audience),
                hackathon_scope=result.get("hackathon_scope", proposal.hackathon_scope),
                success_criteria=result.get("success_criteria", proposal.success_criteria),
                evidence_refs=proposal.evidence_refs,
                template_content="",
                original_proposal_id=proposal.proposal_id,
                is_refined=True,
                web_search_evidence=result.get("key_evidence", all_evidence[:5]),
                conclusions=state.conclusions,
                evidence_confidence=overall_confidence,
                idea_alignment_score=idea_alignment,
            )

        except Exception:
            refined = ProductProposal(
                proposal_id=f"{proposal.proposal_id}_refined",
                gap_id=proposal.gap_id,
                problem_statement=proposal.problem_statement,
                solution_approach=proposal.solution_approach,
                target_audience=proposal.target_audience,
                hackathon_scope=proposal.hackathon_scope,
                success_criteria=proposal.success_criteria,
                evidence_refs=proposal.evidence_refs,
                template_content=proposal.template_content,
                original_proposal_id=proposal.proposal_id,
                is_refined=True,
                web_search_evidence=all_evidence[:5],
                conclusions=state.conclusions,
                evidence_confidence=overall_confidence,
                idea_alignment_score=idea_alignment,
            )

        # Mark output stage as complete
        state.completed_stages.append(PipelineStage.OUTPUT)
        state.updated_at = datetime.utcnow()

        if on_progress:
            on_progress(
                ProgressEvent(
                    source=None,
                    stage=PipelineStage.OUTPUT.value,
                    status=ProgressStatus.COMPLETED,
                    message="Refined proposal generated",
                    current=1,
                    total=1,
                )
            )

        return refined

    def _calculate_overall_confidence(
        self, conclusions: list[Conclusion]
    ) -> ConfidenceLevel:
        """Calculate overall confidence from individual conclusion confidences."""
        if not conclusions:
            return ConfidenceLevel.LOW

        high_count = sum(1 for c in conclusions if c.confidence == ConfidenceLevel.HIGH)
        medium_count = sum(1 for c in conclusions if c.confidence == ConfidenceLevel.MEDIUM)

        if high_count > len(conclusions) / 2:
            return ConfidenceLevel.HIGH
        elif high_count + medium_count > len(conclusions) / 2:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW

    def _calculate_idea_alignment(
        self, state: PipelineState, proposal: ProductProposal
    ) -> Optional[float]:
        """Calculate idea alignment score if user idea was provided."""
        if not state.user_idea:
            return None

        # Simple heuristic: count how many conclusions support the idea
        supporting_count = 0
        for conclusion in state.conclusions:
            if conclusion.verification_status == "verified":
                supporting_count += 1

        if not state.conclusions:
            return 0.5  # Neutral

        return min(1.0, supporting_count / len(state.conclusions))
