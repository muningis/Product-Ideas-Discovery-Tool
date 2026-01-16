"""Proposal refinement with web search research."""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from ..ai.client import AIClientProtocol
from ..scrapers.perplexity import PerplexityClientProtocol
from ..storage.models import (
    AnalysisStage,
    ProductProposal,
    ProgressEvent,
    ProgressStatus,
    RefinementResult,
    WebSearchResult,
)

# Type alias for progress callback
ProgressCallback = Callable[[ProgressEvent], None]


class RefinerError(Exception):
    """Refiner-related error."""

    pass


def load_proposals_from_report(report_path: Path) -> list[ProductProposal]:
    """Load proposals from a report's JSON sidecar file.

    Args:
        report_path: Path to the markdown report or its JSON sidecar.

    Returns:
        List of ProductProposal objects.

    Raises:
        RefinerError: If file not found, invalid JSON, or no proposals.
    """
    # Determine JSON path
    if isinstance(report_path, str):
        report_path = Path(report_path)

    if report_path.suffix == ".json":
        json_path = report_path
    else:
        json_path = report_path.with_suffix(".json")

    if not json_path.exists():
        raise RefinerError(
            f"Report data file not found: {json_path}\n"
            "Note: Only reports generated after this update have JSON data files."
        )

    try:
        with open(json_path) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise RefinerError(f"Invalid JSON in report file: {e}")

    if "proposals" not in data or not data["proposals"]:
        raise RefinerError(
            "No proposals found in the report. "
            "Run the full pipeline first to generate proposals."
        )

    proposals = []
    for prop_data in data["proposals"]:
        # Build ProductProposal from JSON data
        proposal = ProductProposal(
            proposal_id=prop_data.get("proposal_id", f"prop_{len(proposals)+1:03d}"),
            gap_id=prop_data.get("gap_id", ""),
            problem_statement=prop_data.get("problem_statement", ""),
            solution_approach=prop_data.get("solution_approach", ""),
            target_audience=prop_data.get("target_audience", {}),
            hackathon_scope=prop_data.get("hackathon_scope", ""),
            success_criteria=prop_data.get("success_criteria", []),
            evidence_refs=prop_data.get("evidence_refs", []),
            template_content=prop_data.get("template_content", ""),
        )
        proposals.append(proposal)

    return proposals


def write_refined_output(
    result: RefinementResult,
    output_dir: Path,
    template_path: Optional[Path] = None,
) -> Path:
    """Write refined proposal to output files.

    Creates both markdown and JSON sidecar files with referential ID
    back to the original proposal.

    Args:
        result: RefinementResult containing refined proposal.
        output_dir: Directory to write output files.
        template_path: Optional path to custom template.

    Returns:
        Path to the generated markdown file.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate filename with referential ID and timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"refined-{result.original_proposal_id}-{timestamp}"

    md_path = output_dir / f"{filename}.md"
    json_path = output_dir / f"{filename}.json"

    refined = result.refined_proposal

    # Build markdown content
    md_content = _render_refined_proposal_md(result)

    # Build JSON sidecar with referential ID
    json_data = {
        "refinement_id": result.refinement_id,
        "original_proposal_id": result.original_proposal_id,
        "original_report_path": result.original_report_path,
        "is_refined": True,
        "refined_at": datetime.now().isoformat(),
        "web_search_queries": result.web_search_queries,
        "web_search_results_count": len(result.web_search_results),
        "enhanced_evidence": result.enhanced_evidence,
        "proposal": {
            "proposal_id": refined.proposal_id if refined else "",
            "gap_id": refined.gap_id if refined else "",
            "problem_statement": refined.problem_statement if refined else "",
            "solution_approach": refined.solution_approach if refined else "",
            "target_audience": refined.target_audience if refined else {},
            "hackathon_scope": refined.hackathon_scope if refined else "",
            "success_criteria": refined.success_criteria if refined else [],
            "web_search_evidence": refined.web_search_evidence if refined else [],
        },
    }

    # Write files
    md_path.write_text(md_content)
    json_path.write_text(json.dumps(json_data, indent=2, default=str))

    return md_path


def _render_refined_proposal_md(result: RefinementResult) -> str:
    """Render refined proposal to markdown format."""
    refined = result.refined_proposal
    if not refined:
        return "# Refinement Failed\n\nNo refined proposal generated."

    content = f"""# Refined Product Proposal

*Refined from original proposal: {result.original_proposal_id}*
*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*

---

## Problem Definition

{refined.problem_statement}

## Proposed Solution

{refined.solution_approach}

## Target User

"""

    # Format target audience
    if refined.target_audience:
        for key, value in refined.target_audience.items():
            content += f"**{key.replace('_', ' ').title()}**: {value}\n\n"
    else:
        content += "*No target audience specified*\n\n"

    content += f"""## Hackathon Scope

{refined.hackathon_scope or '*No scope defined*'}

## Success Criteria

"""

    if refined.success_criteria:
        for criterion in refined.success_criteria:
            content += f"- {criterion}\n"
    else:
        content += "*No criteria defined*\n"

    content += """
## Web Search Evidence

*Additional market data gathered through web search:*

"""

    if refined.web_search_evidence:
        for evidence in refined.web_search_evidence:
            content += f"> {evidence}\n\n"
    else:
        content += "*No additional evidence gathered*\n"

    # Add enhanced evidence by category
    if result.enhanced_evidence:
        content += "\n### Evidence by Category\n\n"
        for category, facts in result.enhanced_evidence.items():
            content += f"**{category.replace('_', ' ').title()}**:\n"
            for fact in facts[:5]:  # Limit to 5 per category
                content += f"- {fact}\n"
            content += "\n"

    # Add search queries used
    content += "\n---\n\n### Search Queries Used\n\n"
    for i, query in enumerate(result.web_search_queries, 1):
        content += f"{i}. {query}\n"

    content += f"""
---

*Original Proposal ID: {result.original_proposal_id}*
*Refinement ID: {result.refinement_id}*
"""

    return content


class ProposalRefiner:
    """Refine proposals using AI and web search research.

    Takes an existing proposal and enhances it with additional
    market research data gathered through Perplexity web search.
    """

    def __init__(
        self,
        ai_client: AIClientProtocol,
        perplexity_client: PerplexityClientProtocol,
        template_path: Optional[Path] = None,
    ):
        """Initialize refiner.

        Args:
            ai_client: AI client for proposal enhancement.
            perplexity_client: Perplexity client for web search.
            template_path: Optional custom template path.
        """
        self.ai_client = ai_client
        self.perplexity_client = perplexity_client
        self.template_path = template_path

    def generate_search_queries(
        self,
        proposal: ProductProposal,
        num_queries: int = 3,
    ) -> list[str]:
        """Generate web search queries from a proposal.

        Args:
            proposal: The proposal to generate queries for.
            num_queries: Number of queries to generate (max 5).

        Returns:
            List of search query strings.
        """
        num_queries = min(num_queries, 5)

        # Create prompt for AI to generate search queries
        prompt = f"""Based on this product proposal, generate {num_queries} web search queries to validate and enhance the market research.

Product Proposal:
- Problem: {proposal.problem_statement}
- Solution: {proposal.solution_approach}
- Target Users: {json.dumps(proposal.target_audience) if proposal.target_audience else 'Not specified'}

Generate search queries that would help find:
1. Market size and growth data
2. Competitor analysis
3. User needs validation
4. Industry trends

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

        # Fallback to basic query generation if AI returns empty or fails
        base_topic = proposal.problem_statement[:100]
        # Clean up the base topic for better search queries
        base_topic = base_topic.replace(".", "").replace(",", "").strip()
        return [
            f"{base_topic} market size",
            f"{base_topic} user needs research",
            f"{base_topic} competitors analysis",
        ][:num_queries]

    def perform_web_search(
        self,
        queries: list[str],
        on_progress: Optional[ProgressCallback] = None,
    ) -> list[WebSearchResult]:
        """Perform web search for each query.

        Args:
            queries: List of search queries.
            on_progress: Optional progress callback.

        Returns:
            List of WebSearchResult objects.
        """
        results = []

        for i, query in enumerate(queries):
            if on_progress:
                on_progress(ProgressEvent(
                    source=None,
                    stage="search",
                    status=ProgressStatus.IN_PROGRESS,
                    message=f"Query {i+1}/{len(queries)}: {query[:50]}...",
                    current=i,
                    total=len(queries),
                    item_title=query,
                ))

            try:
                result = self.perplexity_client.search(query)
                results.append(result)
            except Exception as e:
                # Create a minimal result on failure
                results.append(WebSearchResult(
                    query=query,
                    response_text=f"Search failed: {e}",
                    citations=[],
                    extracted_facts=[],
                    relevance_score=0.0,
                ))

        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="search",
                status=ProgressStatus.COMPLETED,
                message=f"Completed {len(results)} web searches",
                current=len(results),
                total=len(results),
            ))

        return results

    def analyze_search_results(
        self,
        results: list[WebSearchResult],
    ) -> dict[str, list[str]]:
        """Analyze search results to extract categorized evidence.

        Args:
            results: List of web search results.

        Returns:
            Dictionary mapping category names to lists of evidence strings.
        """
        # Combine all extracted facts
        all_facts = []
        for result in results:
            all_facts.extend(result.extracted_facts)

        if not all_facts:
            # Extract facts from response text if none were pre-extracted
            for result in results:
                if result.response_text:
                    # Simple extraction of sentences with numbers/percentages
                    sentences = result.response_text.split(".")
                    for sentence in sentences:
                        if any(char.isdigit() for char in sentence) or "%" in sentence:
                            cleaned = sentence.strip()
                            if len(cleaned) > 20:
                                all_facts.append(cleaned + ".")

        # Categorize facts using AI
        if all_facts:
            prompt = f"""Categorize these facts into meaningful categories for market research:

Facts:
{json.dumps(all_facts[:20], indent=2)}

Respond with a JSON object where keys are category names and values are lists of relevant facts:
{{
  "market_data": ["facts about market size, growth, etc."],
  "user_needs": ["facts about what users want or need"],
  "competition": ["facts about competitors"],
  "trends": ["facts about industry trends"]
}}

Only include facts that are relevant to each category."""

            try:
                result, _, _ = self.ai_client.call_with_json_response(
                    prompt=prompt,
                    stage=AnalysisStage.REFINE,
                )
                # Filter to only keep dict entries where value is a list of strings
                filtered_result: dict[str, list[str]] = {}
                for key, value in result.items():
                    if isinstance(value, list):
                        # Ensure all items are strings
                        string_items = [str(item) for item in value if item]
                        if string_items:
                            filtered_result[key] = string_items
                if filtered_result:
                    return filtered_result
            except Exception:
                pass

        # Fallback categorization
        return {
            "facts": all_facts[:10] if all_facts else ["No facts extracted from search results"],
        }

    def generate_refined_proposal(
        self,
        original: ProductProposal,
        search_results: list[WebSearchResult],
        on_progress: Optional[ProgressCallback] = None,
    ) -> ProductProposal:
        """Generate refined proposal using original + web search data.

        Args:
            original: The original proposal to refine.
            search_results: Web search results to incorporate.
            on_progress: Optional progress callback.

        Returns:
            New ProductProposal with refinements.
        """
        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="refine",
                status=ProgressStatus.IN_PROGRESS,
                message="Generating refined proposal...",
                current=0,
                total=1,
            ))

        # Gather all evidence from search results
        all_evidence = []
        all_citations = []
        for result in search_results:
            all_evidence.extend(result.extracted_facts)
            all_citations.extend(result.citations)

        # Create refinement prompt
        prompt = f"""Refine this product proposal using the additional market research data.

Original Proposal:
- Problem: {original.problem_statement}
- Solution: {original.solution_approach}
- Target Audience: {json.dumps(original.target_audience)}
- Hackathon Scope: {original.hackathon_scope}
- Success Criteria: {json.dumps(original.success_criteria)}

Additional Market Research:
{json.dumps(all_evidence[:15], indent=2)}

Sources:
{json.dumps(all_citations[:10], indent=2)}

Create a refined proposal that:
1. Strengthens the problem statement with market data
2. Validates or adjusts the target audience
3. Updates success criteria based on industry benchmarks
4. Incorporates relevant market insights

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
                proposal_id=f"{original.proposal_id}_refined",
                gap_id=original.gap_id,
                problem_statement=result.get("problem_statement", original.problem_statement),
                solution_approach=result.get("solution_approach", original.solution_approach),
                target_audience=result.get("target_audience", original.target_audience),
                hackathon_scope=result.get("hackathon_scope", original.hackathon_scope),
                success_criteria=result.get("success_criteria", original.success_criteria),
                evidence_refs=original.evidence_refs,
                template_content="",  # Will be generated later if needed
                original_proposal_id=original.proposal_id,
                is_refined=True,
                web_search_evidence=result.get("key_evidence", all_evidence[:5]),
            )

        except Exception:
            # Return original with minimal enhancements on failure
            refined = ProductProposal(
                proposal_id=f"{original.proposal_id}_refined",
                gap_id=original.gap_id,
                problem_statement=original.problem_statement,
                solution_approach=original.solution_approach,
                target_audience=original.target_audience,
                hackathon_scope=original.hackathon_scope,
                success_criteria=original.success_criteria,
                evidence_refs=original.evidence_refs,
                template_content=original.template_content,
                original_proposal_id=original.proposal_id,
                is_refined=True,
                web_search_evidence=all_evidence[:5],
            )

        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="refine",
                status=ProgressStatus.COMPLETED,
                message="Refined proposal generated",
                current=1,
                total=1,
            ))

        return refined

    def refine(
        self,
        proposal: ProductProposal,
        num_queries: int = 3,
        on_progress: Optional[ProgressCallback] = None,
    ) -> RefinementResult:
        """Run the full refinement workflow.

        Args:
            proposal: Original proposal to refine.
            num_queries: Number of web search queries (1-5).
            on_progress: Optional progress callback.

        Returns:
            RefinementResult with refined proposal and metadata.
        """
        refinement_id = f"ref_{uuid.uuid4().hex[:8]}"

        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="refine",
                status=ProgressStatus.STARTED,
                message=f"Starting refinement of {proposal.proposal_id}",
                current=0,
                total=4,  # 4 steps: queries, search, analyze, generate
            ))

        # Step 1: Generate search queries
        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="generate_queries",
                status=ProgressStatus.IN_PROGRESS,
                message="Generating search queries...",
                current=1,
                total=4,
            ))

        queries = self.generate_search_queries(proposal, num_queries)

        # Step 2: Perform web searches
        search_results = self.perform_web_search(queries, on_progress)

        # Step 3: Analyze search results
        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="analyze",
                status=ProgressStatus.IN_PROGRESS,
                message="Analyzing search results...",
                current=3,
                total=4,
            ))

        enhanced_evidence = self.analyze_search_results(search_results)

        # Step 4: Generate refined proposal
        refined_proposal = self.generate_refined_proposal(
            proposal, search_results, on_progress
        )

        result = RefinementResult(
            refinement_id=refinement_id,
            original_proposal_id=proposal.proposal_id,
            original_report_path="",  # Set by caller
            web_search_queries=queries,
            web_search_results=search_results,
            enhanced_evidence=enhanced_evidence,
            refined_proposal=refined_proposal,
            created_at=datetime.utcnow(),
            output_path="",  # Set after writing
        )

        if on_progress:
            on_progress(ProgressEvent(
                source=None,
                stage="refine",
                status=ProgressStatus.COMPLETED,
                message="Refinement complete",
                current=4,
                total=4,
            ))

        return result
