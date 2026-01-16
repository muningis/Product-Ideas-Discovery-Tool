"""Unit tests for analysis pipeline."""

from unittest.mock import MagicMock, patch

from src.storage.models import ProgressEvent, ProgressStatus, Source


class TestProgressCallback:
    """Tests for pipeline progress callback functionality."""

    def test_progress_callback_type_alias(self) -> None:
        """ProgressCallback type alias is properly defined."""
        from src.analysis.pipeline import ProgressCallback

        # Should be a callable type
        assert ProgressCallback is not None

    def test_progress_event_emitted_for_stages(self) -> None:
        """Progress events are emitted for each analysis stage."""
        from src.analysis.pipeline import AnalysisPipeline

        # Track all progress events
        events: list[ProgressEvent] = []

        def capture_event(event: ProgressEvent) -> None:
            events.append(event)

        # Mock the dependencies
        with patch("src.analysis.pipeline.AIClient"), \
             patch("src.analysis.pipeline.Summarizer") as MockSummarizer, \
             patch("src.analysis.pipeline.CrossReferencer") as MockCrossRef, \
             patch("src.analysis.pipeline.Validator") as MockValidator, \
             patch("src.analysis.pipeline.GapAnalyzer") as MockGapAnalyzer, \
             patch("src.analysis.pipeline.ProposalGenerator") as MockProposalGen:

            # Set up mock return values
            mock_summarizer = MockSummarizer.return_value
            mock_summarizer.summarize_source.return_value = {
                "themes": [],
                "pain_points": [],
                "feature_requests": [],
            }

            mock_cross_ref = MockCrossRef.return_value
            mock_cross_ref.cross_reference.return_value = {"patterns": []}

            mock_validator = MockValidator.return_value
            mock_validator.validate.return_value = {"validated": []}

            mock_gap_analyzer = MockGapAnalyzer.return_value
            mock_gap_analyzer.analyze_gaps.return_value = []
            mock_gap_analyzer.rank_gaps.return_value = []

            mock_proposal_gen = MockProposalGen.return_value
            mock_proposal_gen.generate_proposal.return_value = MagicMock()

            # Mock database
            mock_db = MagicMock()
            mock_db.get_normalized_content_count.return_value = 10

            # Mock config
            mock_config = MagicMock()
            mock_config.analysis.batch_size = 30
            mock_config.analysis.model = "test-model"
            mock_config.analysis.focus = None
            mock_config.analysis.focus_preset = None
            mock_config.output.template_path = "templates/proposal.md"

            mock_env = MagicMock()
            mock_env.anthropic_api_key = "test-key"

            # Create pipeline and run with explicit focus_context
            pipeline = AnalysisPipeline(
                mock_config, mock_env, mock_db, focus_context="Test focus context"
            )

            # Patch the sources check
            pipeline.get_available_sources = MagicMock(
                return_value=[Source.REDDIT, Source.HACKERNEWS]
            )

            pipeline.run(
                sources=[Source.REDDIT, Source.HACKERNEWS],
                use_cache=True,
                top_n=1,
                on_progress=capture_event,
            )

        # Verify events were captured
        assert len(events) > 0

        # Check that we have events for main stages
        stages = {e.stage for e in events}
        assert "summarize" in stages
        assert "cross_reference" in stages
        assert "validate" in stages
        assert "gaps" in stages
        assert "complete" in stages

    def test_progress_event_has_correct_structure(self) -> None:
        """Progress events have all required fields."""
        event = ProgressEvent(
            source=Source.REDDIT,
            stage="summarize",
            status=ProgressStatus.IN_PROGRESS,
            message="Summarizing reddit...",
            current=1,
            total=2,
            item_title="Test item",
        )

        assert event.source == Source.REDDIT
        assert event.stage == "summarize"
        assert event.status == ProgressStatus.IN_PROGRESS
        assert event.message == "Summarizing reddit..."
        assert event.current == 1
        assert event.total == 2
        assert event.item_title == "Test item"
        assert event.timestamp is not None

    def test_progress_status_enum_values(self) -> None:
        """ProgressStatus enum has expected values."""
        assert ProgressStatus.STARTED.value == "started"
        assert ProgressStatus.IN_PROGRESS.value == "in_progress"
        assert ProgressStatus.COMPLETED.value == "completed"
        assert ProgressStatus.FAILED.value == "failed"

    def test_progress_callback_optional(self) -> None:
        """Pipeline runs without progress callback."""
        from src.analysis.pipeline import AnalysisPipeline

        with patch("src.analysis.pipeline.AIClient"), \
             patch("src.analysis.pipeline.Summarizer") as MockSummarizer, \
             patch("src.analysis.pipeline.CrossReferencer") as MockCrossRef, \
             patch("src.analysis.pipeline.Validator") as MockValidator, \
             patch("src.analysis.pipeline.GapAnalyzer") as MockGapAnalyzer, \
             patch("src.analysis.pipeline.ProposalGenerator"):

            # Set up mock return values
            mock_summarizer = MockSummarizer.return_value
            mock_summarizer.summarize_source.return_value = {
                "themes": [],
                "pain_points": [],
                "feature_requests": [],
            }

            mock_cross_ref = MockCrossRef.return_value
            mock_cross_ref.cross_reference.return_value = {"patterns": []}

            mock_validator = MockValidator.return_value
            mock_validator.validate.return_value = {"validated": []}

            mock_gap_analyzer = MockGapAnalyzer.return_value
            mock_gap_analyzer.analyze_gaps.return_value = []
            mock_gap_analyzer.rank_gaps.return_value = []

            # Mock database
            mock_db = MagicMock()
            mock_db.get_normalized_content_count.return_value = 10

            # Mock config
            mock_config = MagicMock()
            mock_config.analysis.batch_size = 30
            mock_config.analysis.model = "test-model"
            mock_config.analysis.focus = None
            mock_config.analysis.focus_preset = None
            mock_config.output.template_path = "templates/proposal.md"

            mock_env = MagicMock()
            mock_env.anthropic_api_key = "test-key"

            # Create pipeline and run without callback
            pipeline = AnalysisPipeline(
                mock_config, mock_env, mock_db, focus_context="Test focus context"
            )
            pipeline.get_available_sources = MagicMock(
                return_value=[Source.REDDIT, Source.HACKERNEWS]
            )

            # Should not raise
            run, gaps, proposals = pipeline.run(
                sources=[Source.REDDIT, Source.HACKERNEWS],
                use_cache=True,
                top_n=1,
                on_progress=None,  # No callback
            )

            assert run is not None


class TestProgressEventContent:
    """Tests for progress event content and formatting."""

    def test_source_specific_progress(self) -> None:
        """Progress events include source-specific information."""
        event = ProgressEvent(
            source=Source.REDDIT,
            stage="summarize",
            status=ProgressStatus.IN_PROGRESS,
            message="Summarizing reddit...",
            current=1,
            total=4,
        )

        assert event.source == Source.REDDIT
        assert "reddit" in event.message.lower()

    def test_item_title_for_detailed_progress(self) -> None:
        """Progress events can include item titles for detailed tracking."""
        event = ProgressEvent(
            stage="proposal",
            status=ProgressStatus.IN_PROGRESS,
            message="Generating proposal 1/3",
            current=1,
            total=3,
            item_title="Users need better testing tools for their code",
        )

        assert event.item_title is not None
        assert "testing tools" in event.item_title

    def test_completed_status_with_count(self) -> None:
        """Completed events can include result counts."""
        event = ProgressEvent(
            stage="gaps",
            status=ProgressStatus.COMPLETED,
            message="Found 5 market gaps",
            current=4,
            total=5,
        )

        assert event.status == ProgressStatus.COMPLETED
        assert "5" in event.message

    def test_failed_status_with_error(self) -> None:
        """Failed events include error information."""
        event = ProgressEvent(
            stage="error",
            status=ProgressStatus.FAILED,
            message="Pipeline failed: API timeout",
        )

        assert event.status == ProgressStatus.FAILED
        assert "failed" in event.message.lower() or "timeout" in event.message.lower()
