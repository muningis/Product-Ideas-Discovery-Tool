"""Stage 2: Cross-Referencer - Find common patterns across sources."""

from typing import Any, Optional

from ..ai.client import AIClient
from ..ai.prompts import CROSS_REFERENCE_PROMPT, DEFAULT_FOCUS_CONTEXT
from ..storage.models import AnalysisStage


class CrossReferencer:
    """Stage 2: Cross-reference findings across sources.

    Identifies:
    - Common patterns across sources
    - Validated pain points
    - Contradictions
    - Unique insights
    """

    def __init__(self, ai_client: AIClient, focus_context: Optional[str] = None):
        """Initialize cross-referencer.

        Args:
            ai_client: AI client for Claude calls.
            focus_context: Focus context to guide analysis.
        """
        self.ai_client = ai_client
        self.focus_context = focus_context or DEFAULT_FOCUS_CONTEXT

    def _format_summaries(self, summaries: dict[str, dict[str, Any]]) -> str:
        """Format summaries for the prompt."""
        formatted = []

        for source, summary in summaries.items():
            section = f"## {source.upper()}\n\n"

            if summary.get("themes"):
                section += "### Themes:\n"
                for theme in summary["themes"][:5]:
                    section += f"- {theme.get('name', 'Unknown')}: {theme.get('description', '')}\n"

            if summary.get("pain_points"):
                section += "\n### Pain Points:\n"
                for pp in summary["pain_points"][:5]:
                    section += f"- {pp.get('description', 'Unknown')} (severity: {pp.get('severity', 'unknown')})\n"

            if summary.get("feature_requests"):
                section += "\n### Feature Requests:\n"
                for fr in summary["feature_requests"][:5]:
                    section += f"- {fr.get('description', 'Unknown')} (demand: {fr.get('demand', 'unknown')})\n"

            formatted.append(section)

        return "\n---\n".join(formatted)

    def cross_reference(
        self,
        summaries: dict[str, dict[str, Any]],
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Cross-reference summaries from all sources.

        Args:
            summaries: Dictionary of source summaries.
            use_cache: Whether to use cached results.

        Returns:
            Cross-referenced findings.
        """
        if not summaries:
            return {
                "common_patterns": [],
                "validated_pain_points": [],
                "contradictions": [],
                "unique_insights": [],
            }

        formatted_summaries = self._format_summaries(summaries)
        prompt = CROSS_REFERENCE_PROMPT.format(
            summaries=formatted_summaries,
            focus_context=self.focus_context,
        )

        result, tokens, cached = self.ai_client.call_with_json_response(
            prompt=prompt,
            stage=AnalysisStage.CROSS_REFERENCE,
            input_data={"summaries_hash": list(summaries.keys())},
            use_cache=use_cache,
        )

        # Ensure all expected keys exist
        return {
            "common_patterns": result.get("common_patterns", []),
            "validated_pain_points": result.get("validated_pain_points", []),
            "contradictions": result.get("contradictions", []),
            "unique_insights": result.get("unique_insights", []),
            "sources_analyzed": list(summaries.keys()),
        }
