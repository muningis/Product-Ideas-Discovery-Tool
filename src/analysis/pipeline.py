"""Analysis pipeline orchestrator - coordinates all analysis stages."""

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from ..ai.client import AIClient
from ..config import AppConfig, EnvSettings, resolve_focus
from ..storage.database import Database
from ..storage.models import AnalysisRun, MarketGap, ProductProposal, RunStatus, Source
from .cross_reference import CrossReferencer
from .gap_analyzer import GapAnalyzer
from .proposal_generator import ProposalGenerator
from .summarizer import Summarizer
from .validator import Validator


class PipelineError(Exception):
    """Pipeline execution error."""

    pass


class AnalysisPipeline:
    """Orchestrate the 5-stage analysis pipeline.

    Stages:
    1. Summarize - Extract themes, pain points, feature requests per source
    2. Cross-reference - Find common patterns across sources
    3. Validate - Verify findings against evidence
    4. Gap Analysis - Identify market gaps
    5. Proposal Generation - Generate product proposals

    Enforces minimum 2 sources rule (FR-025).
    """

    MIN_SOURCES = 2  # FR-025

    def __init__(
        self,
        config: AppConfig,
        env: EnvSettings,
        db: Database,
        focus_context: Optional[str] = None,
    ):
        """Initialize pipeline.

        Args:
            config: Application configuration.
            env: Environment settings.
            db: Database instance.
            focus_context: Custom focus context (overrides config).
        """
        self.config = config
        self.env = env
        self.db = db

        # Resolve focus context
        self.focus_context = focus_context or resolve_focus(config=config)

        # Initialize AI client
        self.ai_client = AIClient(env, config.analysis, db)

        # Initialize stages with focus context
        self.summarizer = Summarizer(
            self.ai_client, db, config.analysis.batch_size, self.focus_context
        )
        self.cross_referencer = CrossReferencer(self.ai_client, self.focus_context)
        self.validator = Validator(self.ai_client)
        self.gap_analyzer = GapAnalyzer(self.ai_client, self.focus_context)

        # Proposal generator with template and focus context
        template_path = Path(config.output.template_path)
        self.proposal_generator = ProposalGenerator(
            self.ai_client,
            template_path if template_path.exists() else None,
            self.focus_context,
        )

    def get_available_sources(self) -> list[Source]:
        """Get sources that have scraped data."""
        available = []
        for source in Source:
            count = self.db.get_normalized_content_count(source)
            if count > 0:
                available.append(source)
        return available

    def validate_sources(self, sources: Optional[list[Source]] = None) -> list[Source]:
        """Validate that enough sources are available.

        Args:
            sources: Specific sources to use, or None for all available.

        Returns:
            List of valid sources.

        Raises:
            PipelineError: If fewer than MIN_SOURCES available.
        """
        available = self.get_available_sources()

        if sources:
            # Filter to requested sources that have data
            valid = [s for s in sources if s in available]
        else:
            valid = available

        if len(valid) < self.MIN_SOURCES:
            raise PipelineError(
                f"Insufficient sources: {len(valid)}/{self.MIN_SOURCES} required. "
                f"Available: {[s.value for s in available]}. "
                "Please scrape more sources first."
            )

        return valid

    def run(
        self,
        sources: Optional[list[Source]] = None,
        use_cache: bool = True,
        top_n: int = 3,
        progress_callback: Optional[Callable[[str, int], None]] = None,
    ) -> tuple[AnalysisRun, list[MarketGap], list[ProductProposal]]:
        """Run the full analysis pipeline.

        Args:
            sources: Specific sources to analyze, or None for all.
            use_cache: Whether to use cached AI responses.
            top_n: Number of proposals to generate.
            progress_callback: Optional callback for progress updates.

        Returns:
            Tuple of (AnalysisRun, MarketGaps, ProductProposals).

        Raises:
            PipelineError: If analysis fails.
        """
        # Validate sources
        valid_sources = self.validate_sources(sources)

        # Create run record with focus description
        run = AnalysisRun(
            run_id=str(uuid.uuid4()),
            date_range_start=datetime.utcnow(),
            date_range_end=datetime.utcnow(),
            sources_used=valid_sources,
            status=RunStatus.IN_PROGRESS,
            focus_description=self.focus_context,
        )
        self.db.create_analysis_run(run)

        try:
            # Stage 1: Summarize
            if progress_callback:
                progress_callback("Summarizing sources...", 20)
            summaries = self.summarizer.summarize_all(valid_sources, use_cache)

            # Stage 2: Cross-reference
            if progress_callback:
                progress_callback("Cross-referencing findings...", 40)
            cross_ref = self.cross_referencer.cross_reference(summaries, use_cache)

            # Stage 3: Validate
            if progress_callback:
                progress_callback("Validating findings...", 60)
            validated = self.validator.validate(cross_ref, summaries, use_cache)

            # Stage 4: Gap Analysis
            if progress_callback:
                progress_callback("Identifying market gaps...", 80)
            gaps = self.gap_analyzer.analyze_gaps(validated, use_cache)
            ranked_gaps = self.gap_analyzer.rank_gaps(gaps)

            # Stage 5: Generate Proposals
            if progress_callback:
                progress_callback("Generating proposals...", 90)
            proposals = self.proposal_generator.generate_proposals(
                ranked_gaps, top_n, use_cache
            )

            # Update run status
            self.db.update_analysis_run(
                run.run_id,
                status=RunStatus.COMPLETED,
                completed_at=datetime.utcnow(),
            )

            if progress_callback:
                progress_callback("Complete", 100)

            return run, ranked_gaps, proposals

        except Exception as e:
            # Mark run as failed
            self.db.update_analysis_run(run.run_id, status=RunStatus.FAILED)
            raise PipelineError(f"Pipeline failed: {e}") from e

    def run_stage(
        self,
        stage: str,
        sources: Optional[list[Source]] = None,
        use_cache: bool = True,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Run a specific pipeline stage.

        Args:
            stage: Stage name (summarize, cross_reference, validate, gaps).
            sources: Sources to analyze.
            use_cache: Whether to use cache.
            **kwargs: Additional arguments for the stage.

        Returns:
            Stage results.
        """
        valid_sources = self.validate_sources(sources)

        if stage == "summarize":
            return self.summarizer.summarize_all(valid_sources, use_cache)

        elif stage == "cross_reference":
            summaries = self.summarizer.summarize_all(valid_sources, use_cache)
            return self.cross_referencer.cross_reference(summaries, use_cache)

        elif stage == "validate":
            summaries = self.summarizer.summarize_all(valid_sources, use_cache)
            cross_ref = self.cross_referencer.cross_reference(summaries, use_cache)
            return self.validator.validate(cross_ref, summaries, use_cache)

        elif stage == "gaps":
            summaries = self.summarizer.summarize_all(valid_sources, use_cache)
            cross_ref = self.cross_referencer.cross_reference(summaries, use_cache)
            validated = self.validator.validate(cross_ref, summaries, use_cache)
            gaps = self.gap_analyzer.analyze_gaps(validated, use_cache)
            return {"gaps": [g.model_dump() for g in gaps]}

        else:
            raise PipelineError(f"Unknown stage: {stage}")

    def get_tokens_used(self) -> int:
        """Get total tokens used in this session."""
        return self.ai_client.get_total_tokens()
