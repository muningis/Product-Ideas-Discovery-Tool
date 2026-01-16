"""Stage 4: Gap Analyzer - Identify market gaps from validated findings."""

from typing import Any, Optional

from ..ai.client import AIClient
from ..ai.prompts import DEFAULT_FOCUS_CONTEXT, GAP_ANALYSIS_PROMPT
from ..storage.models import AnalysisStage, DemandSignal, MarketGap


class GapAnalyzer:
    """Stage 4: Analyze validated findings to identify market gaps.

    Produces MarketGap objects with:
    - Gap description
    - Demand signal strength
    - Competitive landscape
    - Supporting evidence
    """

    def __init__(self, ai_client: AIClient, focus_context: Optional[str] = None):
        """Initialize gap analyzer.

        Args:
            ai_client: AI client for Claude calls.
            focus_context: Focus context to guide analysis.
        """
        self.ai_client = ai_client
        self.focus_context = focus_context or DEFAULT_FOCUS_CONTEXT

    def _format_validated_findings(self, validated: dict[str, Any]) -> str:
        """Format validated findings for gap analysis."""
        sections = []

        # Include high and medium confidence findings
        findings = validated.get("high_confidence", []) + validated.get(
            "medium_confidence", []
        )

        if findings:
            sections.append("## Validated Findings")
            for i, finding in enumerate(findings, 1):
                sections.append(
                    f"{i}. {finding.get('finding', 'Unknown')}\n"
                    f"   Confidence: {finding.get('confidence', 'unknown')}\n"
                    f"   Evidence: {', '.join(finding.get('supporting_evidence', [])[:2])}"
                )

        # Include flagged items as potential opportunities
        flagged = validated.get("flagged_items", [])
        if flagged:
            sections.append("\n## Flagged Items (potential opportunities)")
            for item in flagged[:5]:
                sections.append(
                    f"- {item.get('finding', 'Unknown')}: {item.get('reason', '')}"
                )

        return "\n".join(sections)

    def analyze_gaps(
        self,
        validated: dict[str, Any],
        use_cache: bool = True,
    ) -> list[MarketGap]:
        """Analyze validated findings to identify market gaps.

        Args:
            validated: Validated findings from validator.
            use_cache: Whether to use cached results.

        Returns:
            List of identified market gaps.
        """
        formatted = self._format_validated_findings(validated)
        prompt = GAP_ANALYSIS_PROMPT.format(
            validated_findings=formatted,
            focus_context=self.focus_context,
        )

        result, tokens, cached = self.ai_client.call_with_json_response(
            prompt=prompt,
            stage=AnalysisStage.GAPS,
            input_data={
                "high_confidence_count": len(validated.get("high_confidence", [])),
                "medium_confidence_count": len(validated.get("medium_confidence", [])),
            },
            use_cache=use_cache,
        )

        # Convert to MarketGap objects
        gaps = []
        for gap_data in result.get("market_gaps", []):
            # Map demand signal string to enum
            demand_str = gap_data.get("demand_signal", "medium").lower()
            try:
                demand = DemandSignal(demand_str)
            except ValueError:
                demand = DemandSignal.MEDIUM

            gaps.append(
                MarketGap(
                    gap_id=gap_data.get("gap_id", f"gap_{len(gaps)+1:03d}"),
                    description=gap_data.get("description", ""),
                    demand_signal=demand,
                    competitive_landscape=gap_data.get("competitive_landscape", ""),
                    evidence=gap_data.get("evidence", {}),
                )
            )

        return gaps

    def rank_gaps(self, gaps: list[MarketGap]) -> list[MarketGap]:
        """Rank gaps by potential.

        Args:
            gaps: List of market gaps.

        Returns:
            Sorted list with highest potential first.
        """
        # Score by demand signal and evidence breadth
        def score(gap: MarketGap) -> int:
            demand_score = {"high": 3, "medium": 2, "low": 1}[gap.demand_signal.value]
            evidence_score = len([k for k, v in gap.evidence.items() if v])
            return demand_score * 10 + evidence_score

        return sorted(gaps, key=score, reverse=True)
