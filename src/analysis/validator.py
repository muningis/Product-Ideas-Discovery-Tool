"""Stage 3: Validator - Validate findings against evidence."""

import json
from typing import Any

from ..ai.client import AIClient
from ..ai.prompts import VALIDATE_PROMPT
from ..storage.models import AnalysisStage


class Validator:
    """Stage 3: Validate findings against original evidence.

    Assigns confidence scores and flags low-confidence claims.
    """

    def __init__(self, ai_client: AIClient):
        """Initialize validator.

        Args:
            ai_client: AI client for Claude calls.
        """
        self.ai_client = ai_client

    def _format_findings(self, cross_ref: dict[str, Any]) -> str:
        """Format cross-reference findings for validation."""
        sections = []

        if cross_ref.get("common_patterns"):
            sections.append("## Common Patterns")
            for i, pattern in enumerate(cross_ref["common_patterns"], 1):
                sections.append(
                    f"{i}. {pattern.get('pattern', 'Unknown')} "
                    f"(strength: {pattern.get('strength', 'unknown')}, "
                    f"sources: {', '.join(pattern.get('sources', []))})"
                )

        if cross_ref.get("validated_pain_points"):
            sections.append("\n## Validated Pain Points")
            for i, pp in enumerate(cross_ref["validated_pain_points"], 1):
                sections.append(
                    f"{i}. {pp.get('description', 'Unknown')} "
                    f"(confidence: {pp.get('confidence', 'unknown')})"
                )

        return "\n".join(sections)

    def _format_evidence(self, summaries: dict[str, dict[str, Any]]) -> str:
        """Format original evidence from summaries."""
        sections = []

        for source, summary in summaries.items():
            section = f"## {source.upper()}\n"

            # Include pain points with quotes
            if summary.get("pain_points"):
                for pp in summary["pain_points"]:
                    quotes = pp.get("quotes", [])
                    if quotes:
                        section += f"- {pp.get('description', '')}\n"
                        for quote in quotes[:2]:
                            section += f"  > \"{quote}\"\n"

            # Include feature requests with quotes
            if summary.get("feature_requests"):
                for fr in summary["feature_requests"]:
                    quotes = fr.get("quotes", [])
                    if quotes:
                        section += f"- {fr.get('description', '')}\n"
                        for quote in quotes[:2]:
                            section += f"  > \"{quote}\"\n"

            sections.append(section)

        return "\n---\n".join(sections)

    def validate(
        self,
        cross_ref: dict[str, Any],
        summaries: dict[str, dict[str, Any]],
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Validate cross-referenced findings.

        Args:
            cross_ref: Cross-referenced findings.
            summaries: Original source summaries with evidence.
            use_cache: Whether to use cached results.

        Returns:
            Validated findings with confidence scores.
        """
        findings = self._format_findings(cross_ref)
        evidence = self._format_evidence(summaries)

        prompt = VALIDATE_PROMPT.format(findings=findings, evidence=evidence)

        result, tokens, cached = self.ai_client.call_with_json_response(
            prompt=prompt,
            stage=AnalysisStage.VALIDATE,
            input_data={
                "findings_count": len(cross_ref.get("common_patterns", []))
                + len(cross_ref.get("validated_pain_points", []))
            },
            use_cache=use_cache,
        )

        # Separate by confidence level
        validated = result.get("validated_findings", [])
        high_confidence = [f for f in validated if f.get("confidence") == "high"]
        medium_confidence = [f for f in validated if f.get("confidence") == "medium"]
        low_confidence = [f for f in validated if f.get("confidence") == "low"]

        return {
            "validated_findings": validated,
            "high_confidence": high_confidence,
            "medium_confidence": medium_confidence,
            "low_confidence": low_confidence,
            "flagged_items": result.get("flagged_items", []),
            "summary": result.get("validation_summary", {}),
        }
