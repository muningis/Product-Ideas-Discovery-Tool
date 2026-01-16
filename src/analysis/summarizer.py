"""Stage 1: Source Summarizer - Extract themes, pain points, and feature requests."""

from typing import Any, Optional

from ..ai.client import AIClient
from ..ai.prompts import DEFAULT_FOCUS_CONTEXT, SUMMARIZE_PROMPT
from ..storage.database import Database
from ..storage.models import AnalysisStage, NormalizedContent, Source


class Summarizer:
    """Stage 1: Summarize content from each source.

    Batches normalized content and extracts:
    - Themes
    - Pain points
    - Feature requests
    """

    def __init__(
        self,
        ai_client: AIClient,
        db: Database,
        batch_size: int = 30,
        focus_context: Optional[str] = None,
    ):
        """Initialize summarizer.

        Args:
            ai_client: AI client for Claude calls.
            db: Database instance.
            batch_size: Number of items per API call.
            focus_context: Focus context to guide analysis.
        """
        self.ai_client = ai_client
        self.db = db
        self.batch_size = batch_size
        self.focus_context = focus_context or DEFAULT_FOCUS_CONTEXT

    def _batch_content(
        self, content: list[NormalizedContent]
    ) -> list[list[NormalizedContent]]:
        """Split content into batches."""
        return [
            content[i : i + self.batch_size]
            for i in range(0, len(content), self.batch_size)
        ]

    def _format_content_for_prompt(self, content: list[NormalizedContent]) -> str:
        """Format content items for the prompt."""
        formatted = []
        for i, item in enumerate(content, 1):
            text = f"{i}. "
            if item.title:
                text += f"[{item.content_type.value}] {item.title}\n"
            if item.body:
                # Truncate very long bodies
                body = item.body[:1000] + "..." if len(item.body) > 1000 else item.body
                text += f"   {body}\n"
            text += f"   (engagement: {item.engagement_score}/100)"
            formatted.append(text)
        return "\n\n".join(formatted)

    def summarize_source(
        self,
        source: Source,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Summarize all content from a single source.

        Args:
            source: Source to summarize.
            use_cache: Whether to use cached results.

        Returns:
            Combined summary for the source.
        """
        # Get content for this source
        content = self.db.get_normalized_content(source=source)

        if not content:
            return {
                "themes": [],
                "pain_points": [],
                "feature_requests": [],
                "summary": f"No content found for {source.value}",
            }

        # Process in batches
        batches = self._batch_content(content)
        all_themes = []
        all_pain_points = []
        all_feature_requests = []

        for batch in batches:
            formatted_content = self._format_content_for_prompt(batch)
            prompt = SUMMARIZE_PROMPT.format(
                source=source.value,
                content=formatted_content,
                focus_context=self.focus_context,
            )

            result, tokens, cached = self.ai_client.call_with_json_response(
                prompt=prompt,
                stage=AnalysisStage.SUMMARIZE,
                input_data={"source": source.value, "content_ids": [c.id for c in batch]},
                use_cache=use_cache,
            )

            all_themes.extend(result.get("themes", []))
            all_pain_points.extend(result.get("pain_points", []))
            all_feature_requests.extend(result.get("feature_requests", []))

        # Deduplicate and combine results
        return {
            "source": source.value,
            "themes": self._dedupe_by_key(all_themes, "name")[:10],
            "pain_points": self._dedupe_by_key(all_pain_points, "description")[:10],
            "feature_requests": self._dedupe_by_key(all_feature_requests, "description")[:10],
            "item_count": len(content),
        }

    def _dedupe_by_key(
        self, items: list[dict[str, Any]], key: str
    ) -> list[dict[str, Any]]:
        """Deduplicate items by a key, keeping first occurrence."""
        seen = set()
        result = []
        for item in items:
            value = item.get(key, "").lower()
            if value and value not in seen:
                seen.add(value)
                result.append(item)
        return result

    def summarize_all(
        self,
        sources: list[Source],
        use_cache: bool = True,
    ) -> dict[str, dict[str, Any]]:
        """Summarize content from all specified sources.

        Args:
            sources: List of sources to summarize.
            use_cache: Whether to use cached results.

        Returns:
            Dictionary mapping source name to summary.
        """
        summaries = {}
        for source in sources:
            summaries[source.value] = self.summarize_source(source, use_cache)
        return summaries
