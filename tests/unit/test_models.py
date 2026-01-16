"""Unit tests for storage models."""

import pytest
from datetime import datetime

from src.storage.models import (
    Source,
    ContentType,
    AnalysisStage,
    RunStatus,
    DemandSignal,
    RawPost,
    NormalizedContent,
    AnalysisCache,
    AnalysisRun,
    MarketGap,
    ProductProposal,
)


class TestEnums:
    """Test enum values."""

    def test_source_values(self):
        assert Source.PRODUCTHUNT.value == "producthunt"
        assert Source.REDDIT.value == "reddit"
        assert Source.TWITTER.value == "twitter"
        assert Source.HACKERNEWS.value == "hackernews"

    def test_content_type_values(self):
        assert ContentType.PRODUCT_LAUNCH.value == "product_launch"
        assert ContentType.USER_REQUEST.value == "user_request"
        assert ContentType.COMPLAINT.value == "complaint"
        assert ContentType.FEATURE_REQUEST.value == "feature_request"
        assert ContentType.DISCUSSION.value == "discussion"

    def test_analysis_stage_values(self):
        assert AnalysisStage.SUMMARIZE.value == "summarize"
        assert AnalysisStage.CROSS_REFERENCE.value == "cross_reference"
        assert AnalysisStage.VALIDATE.value == "validate"
        assert AnalysisStage.GAPS.value == "gaps"
        assert AnalysisStage.PROPOSAL.value == "proposal"

    def test_run_status_values(self):
        assert RunStatus.IN_PROGRESS.value == "in_progress"
        assert RunStatus.COMPLETED.value == "completed"
        assert RunStatus.FAILED.value == "failed"
        assert RunStatus.CANCELLED.value == "cancelled"

    def test_demand_signal_values(self):
        assert DemandSignal.HIGH.value == "high"
        assert DemandSignal.MEDIUM.value == "medium"
        assert DemandSignal.LOW.value == "low"


class TestRawPost:
    """Test RawPost model."""

    def test_create_raw_post(self):
        post = RawPost(
            source=Source.REDDIT,
            external_id="abc123",
            data={"title": "Test", "score": 100},
        )
        assert post.source == Source.REDDIT
        assert post.external_id == "abc123"
        assert post.data["title"] == "Test"
        assert post.scraped_at is not None

    def test_raw_post_with_id(self):
        post = RawPost(
            id=1,
            source=Source.PRODUCTHUNT,
            external_id="ph_123",
            data={"name": "Product"},
        )
        assert post.id == 1


class TestNormalizedContent:
    """Test NormalizedContent model."""

    def test_create_normalized_content(self):
        content = NormalizedContent(
            raw_post_id=1,
            content_type=ContentType.FEATURE_REQUEST,
            title="Need dark mode",
            body="Please add dark mode support",
            engagement_score=75,
            source=Source.REDDIT,
            external_url="https://reddit.com/r/test/123",
        )
        assert content.content_type == ContentType.FEATURE_REQUEST
        assert content.engagement_score == 75
        assert content.source == Source.REDDIT

    def test_engagement_score_bounds(self):
        # Valid scores
        content = NormalizedContent(
            raw_post_id=1,
            content_type=ContentType.DISCUSSION,
            source=Source.HACKERNEWS,
            engagement_score=0,
        )
        assert content.engagement_score == 0

        content = NormalizedContent(
            raw_post_id=1,
            content_type=ContentType.DISCUSSION,
            source=Source.HACKERNEWS,
            engagement_score=100,
        )
        assert content.engagement_score == 100

    def test_optional_fields(self):
        content = NormalizedContent(
            raw_post_id=1,
            content_type=ContentType.COMPLAINT,
            source=Source.TWITTER,
            engagement_score=50,  # Required field
        )
        assert content.title is None
        assert content.body is None
        assert content.external_url is None


class TestAnalysisCache:
    """Test AnalysisCache model."""

    def test_create_cache_entry(self):
        # Input hash must be exactly 64 characters (SHA-256 hex)
        valid_hash = "a" * 64
        cache = AnalysisCache(
            stage=AnalysisStage.SUMMARIZE,
            input_hash=valid_hash,
            output={"themes": ["AI", "automation"]},
            model_used="claude-sonnet-4-20250514",
            tokens_used=1500,
        )
        assert cache.stage == AnalysisStage.SUMMARIZE
        assert cache.input_hash == valid_hash
        assert "themes" in cache.output
        assert cache.tokens_used == 1500


class TestAnalysisRun:
    """Test AnalysisRun model."""

    def test_create_analysis_run(self):
        run = AnalysisRun(
            run_id="run_123",
            date_range_start=datetime(2024, 1, 1),
            date_range_end=datetime(2024, 1, 31),
            sources_used=[Source.REDDIT, Source.HACKERNEWS],
            status=RunStatus.IN_PROGRESS,
        )
        assert run.run_id == "run_123"
        assert len(run.sources_used) == 2
        assert run.status == RunStatus.IN_PROGRESS
        assert run.completed_at is None

    def test_completed_run(self):
        run = AnalysisRun(
            run_id="run_456",
            sources_used=[Source.PRODUCTHUNT],
            status=RunStatus.COMPLETED,
            final_output_path="/path/to/report.md",
            completed_at=datetime.utcnow(),
        )
        assert run.status == RunStatus.COMPLETED
        assert run.final_output_path is not None
        assert run.completed_at is not None


class TestMarketGap:
    """Test MarketGap model."""

    def test_create_market_gap(self):
        gap = MarketGap(
            gap_id="gap_001",
            description="No good solution for X",
            demand_signal=DemandSignal.HIGH,
            evidence={
                "reddit": ["Quote 1", "Quote 2"],
                "hackernews": ["Quote 3"],
            },
            competitive_landscape="Few competitors, all have issues",
        )
        assert gap.gap_id == "gap_001"
        assert gap.demand_signal == DemandSignal.HIGH
        assert len(gap.evidence) == 2


class TestProductProposal:
    """Test ProductProposal model."""

    def test_create_proposal(self):
        proposal = ProductProposal(
            proposal_id="prop_001",
            gap_id="gap_001",
            problem_statement="Users need better X",
            solution_approach="Build Y that does Z",
            evidence_refs=["quote_1", "quote_2"],
            template_content="# Product Proposal\n...",
        )
        assert proposal.proposal_id == "prop_001"
        assert proposal.gap_id == "gap_001"
        assert len(proposal.evidence_refs) == 2
        assert "Product Proposal" in proposal.template_content
