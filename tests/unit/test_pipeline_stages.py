"""Tests for pipeline stages functionality."""

import json
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from src.storage.models import (
    Conclusion,
    ConfidenceLevel,
    PipelineStage,
    PipelineState,
    ProductProposal,
    VerificationResult,
    WebSearchResult,
)


class TestPipelineStateCreation:
    """Tests for creating and managing pipeline state."""

    def test_create_initial_state(self, sample_product_proposal):
        """Test creating initial pipeline state from a proposal."""
        from src.analysis.pipeline_stages import create_initial_state

        state = create_initial_state(sample_product_proposal)

        assert state is not None
        assert state.original_proposal_id == sample_product_proposal.proposal_id
        assert state.current_stage == PipelineStage.RESEARCH
        assert state.completed_stages == []
        assert state.user_idea is None
        assert state.is_quick_mode is False

    def test_create_initial_state_with_idea(self, sample_product_proposal):
        """Test creating initial state with user idea."""
        from src.analysis.pipeline_stages import create_initial_state

        user_idea = "A mobile app for developer productivity"
        state = create_initial_state(sample_product_proposal, user_idea=user_idea)

        assert state.user_idea == user_idea

    def test_create_initial_state_quick_mode(self, sample_product_proposal):
        """Test creating initial state in quick mode."""
        from src.analysis.pipeline_stages import create_initial_state

        state = create_initial_state(sample_product_proposal, is_quick_mode=True)

        assert state.is_quick_mode is True
        assert PipelineStage.ANALYZE in state.skipped_stages
        assert PipelineStage.VERIFY in state.skipped_stages


class TestPipelineStatePersistence:
    """Tests for saving and loading pipeline state."""

    def test_save_state(self, sample_product_proposal, temp_dir):
        """Test saving pipeline state to JSON file."""
        from src.analysis.pipeline_stages import create_initial_state, save_state

        state = create_initial_state(
            sample_product_proposal,
            original_report_path="/some/path/report.md",
        )

        state_path = save_state(state, temp_dir)

        assert state_path.exists()
        assert state_path.suffix == ".json"
        assert "state" in state_path.name

        # Verify JSON structure
        with open(state_path) as f:
            data = json.load(f)

        assert data["schema_version"] == "1.0"
        assert data["state_id"] == state.state_id
        assert data["original_proposal_id"] == sample_product_proposal.proposal_id
        assert data["current_stage"] == "research"

    def test_load_state(self, sample_product_proposal, temp_dir):
        """Test loading pipeline state from JSON file."""
        from src.analysis.pipeline_stages import (
            create_initial_state,
            save_state,
            load_state,
        )

        # Create and save state
        original_state = create_initial_state(
            sample_product_proposal,
            user_idea="Test idea",
            original_report_path="/path/to/report.md",
        )
        original_state.research_results = [
            WebSearchResult(
                query="test query",
                response_text="test response",
                citations=["https://example.com"],
                extracted_facts=["fact 1", "fact 2"],
                relevance_score=0.8,
            )
        ]
        state_path = save_state(original_state, temp_dir)

        # Load state
        loaded_state = load_state(state_path)

        assert loaded_state.state_id == original_state.state_id
        assert loaded_state.original_proposal_id == original_state.original_proposal_id
        assert loaded_state.user_idea == "Test idea"
        assert len(loaded_state.research_results) == 1
        assert loaded_state.research_results[0].query == "test query"

    def test_load_state_invalid_version(self, temp_dir):
        """Test error handling for incompatible state file version."""
        from src.analysis.pipeline_stages import load_state, PipelineStageError

        invalid_state = {
            "schema_version": "99.0",  # Invalid version
            "state_id": "test",
            "original_proposal_id": "prop_001",
        }

        state_path = temp_dir / "invalid_state.json"
        state_path.write_text(json.dumps(invalid_state))

        with pytest.raises(PipelineStageError, match="Incompatible"):
            load_state(state_path)

    def test_load_state_file_not_found(self, temp_dir):
        """Test error handling when state file doesn't exist."""
        from src.analysis.pipeline_stages import load_state, PipelineStageError

        nonexistent = temp_dir / "nonexistent.json"

        with pytest.raises(PipelineStageError, match="not found"):
            load_state(nonexistent)


class TestPipelineStageExecution:
    """Tests for individual pipeline stage execution (US2)."""

    def test_research_stage_execution(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test research stage executes and updates state."""
        from src.analysis.pipeline_stages import ResearchStage, create_initial_state

        state = create_initial_state(sample_product_proposal)
        stage = ResearchStage(mock_perplexity_client, mock_ai_client)

        updated_state = stage.execute(state, sample_product_proposal, num_queries=2)

        assert PipelineStage.RESEARCH in updated_state.completed_stages
        assert updated_state.current_stage == PipelineStage.ANALYZE
        assert len(updated_state.research_results) == 2

    def test_analyze_stage_execution(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test analyze stage executes and updates state."""
        from src.analysis.pipeline_stages import (
            ResearchStage,
            AnalyzeStage,
            create_initial_state,
        )

        # Run research first
        state = create_initial_state(sample_product_proposal)
        research_stage = ResearchStage(mock_perplexity_client, mock_ai_client)
        state = research_stage.execute(state, sample_product_proposal, num_queries=2)

        # Now run analyze
        analyze_stage = AnalyzeStage(mock_ai_client)
        updated_state = analyze_stage.execute(state)

        assert PipelineStage.ANALYZE in updated_state.completed_stages
        assert updated_state.current_stage == PipelineStage.CONCLUDE
        assert len(updated_state.analysis_themes) > 0

    def test_conclude_stage_execution(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test conclude stage executes and updates state."""
        from src.analysis.pipeline_stages import (
            ResearchStage,
            AnalyzeStage,
            ConcludeStage,
            create_initial_state,
        )

        # Run research and analyze first
        state = create_initial_state(sample_product_proposal)
        research_stage = ResearchStage(mock_perplexity_client, mock_ai_client)
        state = research_stage.execute(state, sample_product_proposal, num_queries=2)

        analyze_stage = AnalyzeStage(mock_ai_client)
        state = analyze_stage.execute(state)

        # Now run conclude
        conclude_stage = ConcludeStage(mock_ai_client)
        updated_state = conclude_stage.execute(state, sample_product_proposal)

        assert PipelineStage.CONCLUDE in updated_state.completed_stages
        assert updated_state.current_stage == PipelineStage.VERIFY
        assert len(updated_state.conclusions) > 0

    def test_verify_stage_execution(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test verify stage executes and updates conclusions."""
        from src.analysis.pipeline_stages import (
            ResearchStage,
            AnalyzeStage,
            ConcludeStage,
            VerifyStage,
            create_initial_state,
        )

        # Run through to conclude
        state = create_initial_state(sample_product_proposal)
        research_stage = ResearchStage(mock_perplexity_client, mock_ai_client)
        state = research_stage.execute(state, sample_product_proposal, num_queries=2)

        analyze_stage = AnalyzeStage(mock_ai_client)
        state = analyze_stage.execute(state)

        conclude_stage = ConcludeStage(mock_ai_client)
        state = conclude_stage.execute(state, sample_product_proposal)

        # Now run verify
        verify_stage = VerifyStage(mock_perplexity_client, mock_ai_client, max_verification_searches=3)
        updated_state = verify_stage.execute(state)

        assert PipelineStage.VERIFY in updated_state.completed_stages
        assert updated_state.current_stage == PipelineStage.OUTPUT
        # Should have verification results
        assert len(updated_state.verification_results) > 0
        # At least one conclusion should have been updated
        verified_count = sum(1 for c in updated_state.conclusions if c.verification_status != "pending")
        assert verified_count > 0

    def test_output_stage_execution(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test output stage generates refined proposal."""
        from src.analysis.pipeline_stages import (
            ResearchStage,
            ConcludeStage,
            OutputStage,
            create_initial_state,
        )

        # Run minimal pipeline (skip analyze/verify for speed)
        state = create_initial_state(sample_product_proposal, is_quick_mode=True)
        research_stage = ResearchStage(mock_perplexity_client, mock_ai_client)
        state = research_stage.execute(state, sample_product_proposal, num_queries=2)

        conclude_stage = ConcludeStage(mock_ai_client)
        state = conclude_stage.execute(state, sample_product_proposal)

        # Skip to output
        state.current_stage = PipelineStage.OUTPUT

        output_stage = OutputStage(mock_ai_client)
        refined = output_stage.execute(state, sample_product_proposal)

        assert refined is not None
        assert refined.is_refined is True
        assert refined.original_proposal_id == sample_product_proposal.proposal_id


class TestPipelineStageOrder:
    """Tests for pipeline stage execution order (US2 - T021)."""

    def test_stages_execute_in_correct_order(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test that stages execute in the correct sequence."""
        from src.analysis.pipeline_stages import (
            ResearchStage,
            AnalyzeStage,
            ConcludeStage,
            VerifyStage,
            OutputStage,
            create_initial_state,
        )

        state = create_initial_state(sample_product_proposal)

        # Execute all stages in order
        research_stage = ResearchStage(mock_perplexity_client, mock_ai_client)
        state = research_stage.execute(state, sample_product_proposal, num_queries=2)
        assert state.completed_stages == [PipelineStage.RESEARCH]

        analyze_stage = AnalyzeStage(mock_ai_client)
        state = analyze_stage.execute(state)
        assert state.completed_stages == [PipelineStage.RESEARCH, PipelineStage.ANALYZE]

        conclude_stage = ConcludeStage(mock_ai_client)
        state = conclude_stage.execute(state, sample_product_proposal)
        assert state.completed_stages == [
            PipelineStage.RESEARCH,
            PipelineStage.ANALYZE,
            PipelineStage.CONCLUDE,
        ]

        verify_stage = VerifyStage(mock_perplexity_client, mock_ai_client)
        state = verify_stage.execute(state)
        assert state.completed_stages == [
            PipelineStage.RESEARCH,
            PipelineStage.ANALYZE,
            PipelineStage.CONCLUDE,
            PipelineStage.VERIFY,
        ]

        output_stage = OutputStage(mock_ai_client)
        refined = output_stage.execute(state, sample_product_proposal)
        assert PipelineStage.OUTPUT in state.completed_stages

    def test_quick_mode_skips_analyze_and_verify(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test that quick mode skips Analyze and Verify stages."""
        from src.analysis.pipeline_stages import create_initial_state

        state = create_initial_state(sample_product_proposal, is_quick_mode=True)

        assert PipelineStage.ANALYZE in state.skipped_stages
        assert PipelineStage.VERIFY in state.skipped_stages


class TestConfidenceCalculation:
    """Tests for confidence level calculation (US3 - T035)."""

    def test_high_confidence_when_verified_no_contradictions(self):
        """Test HIGH confidence when verified with no contradictions."""
        from src.analysis.pipeline_stages import calculate_confidence

        confidence = calculate_confidence(
            verification_succeeded=True,
            confirming_count=3,
            contradicting_count=0,
        )

        assert confidence == ConfidenceLevel.HIGH

    def test_medium_confidence_when_verified_with_contradictions(self):
        """Test MEDIUM confidence when verified but has contradictions."""
        from src.analysis.pipeline_stages import calculate_confidence

        confidence = calculate_confidence(
            verification_succeeded=True,
            confirming_count=3,
            contradicting_count=1,
        )

        assert confidence == ConfidenceLevel.MEDIUM

    def test_medium_confidence_when_failed_with_evidence(self):
        """Test MEDIUM confidence when verification failed but has evidence."""
        from src.analysis.pipeline_stages import calculate_confidence

        confidence = calculate_confidence(
            verification_succeeded=False,
            confirming_count=2,
            contradicting_count=0,
        )

        assert confidence == ConfidenceLevel.MEDIUM

    def test_low_confidence_when_failed_no_evidence(self):
        """Test LOW confidence when verification failed with no evidence."""
        from src.analysis.pipeline_stages import calculate_confidence

        confidence = calculate_confidence(
            verification_succeeded=False,
            confirming_count=0,
            contradicting_count=0,
        )

        assert confidence == ConfidenceLevel.LOW

    def test_low_confidence_when_no_confirming(self):
        """Test LOW confidence when verified but no confirming facts."""
        from src.analysis.pipeline_stages import calculate_confidence

        confidence = calculate_confidence(
            verification_succeeded=True,
            confirming_count=0,
            contradicting_count=0,
        )

        assert confidence == ConfidenceLevel.LOW


class TestProgressCallbacks:
    """Tests for progress event emission (US4 - T042)."""

    def test_research_stage_emits_progress(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test that research stage emits progress events."""
        from src.analysis.pipeline_stages import ResearchStage, create_initial_state
        from src.storage.models import ProgressStatus

        state = create_initial_state(sample_product_proposal)
        stage = ResearchStage(mock_perplexity_client, mock_ai_client)

        events = []

        def capture_progress(event):
            events.append(event)

        stage.execute(state, sample_product_proposal, num_queries=2, on_progress=capture_progress)

        # Should have started, progress, and completed events
        assert len(events) >= 3
        assert any(e.status == ProgressStatus.STARTED for e in events)
        assert any(e.status == ProgressStatus.COMPLETED for e in events)

    def test_all_stages_emit_progress(
        self, sample_product_proposal, mock_ai_client, mock_perplexity_client
    ):
        """Test that all stages emit progress events."""
        from src.analysis.pipeline_stages import (
            ResearchStage,
            AnalyzeStage,
            ConcludeStage,
            create_initial_state,
        )
        from src.storage.models import ProgressStatus

        state = create_initial_state(sample_product_proposal)
        events = []

        def capture_progress(event):
            events.append(event)

        # Research
        research_stage = ResearchStage(mock_perplexity_client, mock_ai_client)
        state = research_stage.execute(
            state, sample_product_proposal, num_queries=2, on_progress=capture_progress
        )

        # Analyze
        analyze_stage = AnalyzeStage(mock_ai_client)
        state = analyze_stage.execute(state, on_progress=capture_progress)

        # Conclude
        conclude_stage = ConcludeStage(mock_ai_client)
        state = conclude_stage.execute(state, sample_product_proposal, on_progress=capture_progress)

        # Check we have events from all stages
        stages_with_events = set(e.stage for e in events)
        assert PipelineStage.RESEARCH.value in stages_with_events
        assert PipelineStage.ANALYZE.value in stages_with_events
        assert PipelineStage.CONCLUDE.value in stages_with_events
