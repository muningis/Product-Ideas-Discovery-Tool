"""Integration tests for the full refinement flow."""

import json

import pytest

from src.storage.models import RefinementResult


class TestFullRefinementFlow:
    """Integration tests for the complete proposal refinement workflow."""

    @pytest.fixture
    def sample_report_with_proposals(self, temp_dir):
        """Create a realistic report with proposals for testing."""
        report_data = {
            "run": {
                "run_id": "run_integration_test",
                "status": "completed",
                "sources": ["reddit", "hackernews", "producthunt"],
                "created_at": "2026-01-16T09:00:00",
                "completed_at": "2026-01-16T09:30:00",
            },
            "gaps": [
                {
                    "gap_id": "gap_int_001",
                    "description": "Small businesses struggle with inventory management",
                    "demand_signal": "high",
                    "competitive_landscape": "QuickBooks, Zoho - but too complex for micro-businesses",
                    "evidence": {
                        "reddit": [
                            "I run a small bakery and Excel is killing me",
                            "Need simple inventory for my craft store",
                        ],
                        "hackernews": ["Ask HN: Simple inventory for small shops?"],
                    },
                },
            ],
            "proposals": [
                {
                    "proposal_id": "prop_int_001",
                    "gap_id": "gap_int_001",
                    "product_name": "SimpleStock",
                    "tagline": "Inventory management for the rest of us",
                    "problem_statement": (
                        "Small business owners waste hours managing inventory in spreadsheets. "
                        "Existing solutions are designed for enterprises and overwhelm solo operators."
                    ),
                    "solution_approach": (
                        "A mobile-first inventory app with barcode scanning, "
                        "automatic reorder alerts, and QuickBooks sync."
                    ),
                    "target_audience": {
                        "primary": "Solo business owners and micro-businesses",
                        "secondary": "Part-time sellers on Etsy/eBay",
                    },
                    "hackathon_scope": "MVP: barcode scan, basic tracking, low-stock alerts",
                    "success_criteria": [
                        "100 beta signups in first week",
                        "80% weekly active retention",
                        "NPS score > 40",
                    ],
                    "key_features": [
                        "Barcode scanning via phone camera",
                        "Low stock alerts",
                        "Simple reporting",
                    ],
                    "evidence_refs": ["reddit_001", "reddit_002", "hn_001"],
                    "risks": [
                        "May be too simple for growing businesses",
                        "Barcode scanning accuracy",
                    ],
                    "next_steps": [
                        "User interviews with 5 small business owners",
                        "Build barcode scanning prototype",
                    ],
                    "confidence_score": 0.78,
                },
            ],
            "stats": {
                "gaps_found": 1,
                "proposals_generated": 1,
                "high_demand_gaps": 1,
            },
        }

        json_path = temp_dir / "integration-report.json"
        json_path.write_text(json.dumps(report_data, indent=2))

        md_path = temp_dir / "integration-report.md"
        md_path.write_text("# Integration Test Report\n\nContent here...")

        return json_path

    def test_end_to_end_refinement(
        self,
        sample_report_with_proposals,
        mock_ai_client,
        mock_perplexity_client,
        temp_dir,
    ):
        """Test the complete refinement flow from report to refined output."""
        from src.analysis.refiner import (
            ProposalRefiner,
            load_proposals_from_report,
            write_refined_output,
        )

        # Step 1: Load proposal from report
        proposals = load_proposals_from_report(sample_report_with_proposals)
        assert len(proposals) == 1

        original_proposal = proposals[0]
        assert original_proposal.proposal_id == "prop_int_001"

        # Step 2: Initialize refiner with mocks
        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        # Step 3: Run refinement
        result = refiner.refine(original_proposal, num_queries=3)

        # Step 4: Verify refinement result
        assert isinstance(result, RefinementResult)
        assert result.original_proposal_id == "prop_int_001"
        assert len(result.web_search_queries) > 0
        assert len(result.web_search_results) > 0
        assert result.refined_proposal is not None

        # Step 5: Verify refined proposal has enhancements
        refined = result.refined_proposal
        assert refined.is_refined is True
        assert refined.original_proposal_id == "prop_int_001"
        assert len(refined.web_search_evidence) > 0

        # Step 6: Write output
        output_path = write_refined_output(result, temp_dir)
        assert output_path.exists()

        # Step 7: Verify output content
        content = output_path.read_text()
        assert len(content) > 0

        # Verify JSON sidecar
        json_output = output_path.with_suffix(".json")
        assert json_output.exists()

        json_data = json.loads(json_output.read_text())
        assert json_data["original_proposal_id"] == "prop_int_001"
        assert json_data["is_refined"] is True

    def test_refinement_with_multiple_queries(
        self,
        sample_report_with_proposals,
        mock_ai_client,
        mock_perplexity_client,
    ):
        """Test refinement with different numbers of search queries."""
        from src.analysis.refiner import ProposalRefiner, load_proposals_from_report

        proposals = load_proposals_from_report(sample_report_with_proposals)
        original = proposals[0]

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        # Test with 1 query
        result_1 = refiner.refine(original, num_queries=1)
        assert len(result_1.web_search_queries) == 1
        assert len(result_1.web_search_results) == 1

        # Reset mock
        mock_perplexity_client.calls.clear()

        # Test with 5 queries (max)
        result_5 = refiner.refine(original, num_queries=5)
        assert len(result_5.web_search_queries) <= 5
        assert len(result_5.web_search_results) <= 5

    def test_refinement_preserves_original_data(
        self,
        sample_report_with_proposals,
        mock_ai_client,
        mock_perplexity_client,
    ):
        """Test that refinement doesn't lose original proposal data."""
        from src.analysis.refiner import ProposalRefiner, load_proposals_from_report

        proposals = load_proposals_from_report(sample_report_with_proposals)
        original = proposals[0]

        # Store original values
        original_id = original.proposal_id
        original_gap_id = original.gap_id

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        result = refiner.refine(original, num_queries=2)
        refined = result.refined_proposal

        # Original data should be preserved or enhanced, not lost
        assert result.original_proposal_id == original_id
        assert refined.gap_id == original_gap_id
        # Problem statement may be enhanced but should relate to original
        assert len(refined.problem_statement) > 0

    def test_refinement_output_has_referential_id(
        self,
        sample_report_with_proposals,
        mock_ai_client,
        mock_perplexity_client,
        temp_dir,
    ):
        """Test that output files contain referential ID to original."""
        from src.analysis.refiner import (
            ProposalRefiner,
            load_proposals_from_report,
            write_refined_output,
        )

        proposals = load_proposals_from_report(sample_report_with_proposals)
        original = proposals[0]

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        result = refiner.refine(original, num_queries=2)
        result.original_report_path = str(sample_report_with_proposals)

        output_path = write_refined_output(result, temp_dir)

        # Check JSON sidecar for referential ID
        json_data = json.loads(output_path.with_suffix(".json").read_text())
        assert "original_proposal_id" in json_data
        assert json_data["original_proposal_id"] == "prop_int_001"

        # Check markdown content mentions the reference
        md_content = output_path.read_text()
        # The template should include reference to original
        assert "prop_int_001" in md_content or "original" in md_content.lower()


class TestRefinementErrorHandling:
    """Tests for error handling in the refinement flow."""

    def test_handles_missing_report(self, temp_dir, mock_ai_client, mock_perplexity_client):
        """Test handling of missing report file."""
        from src.analysis.refiner import load_proposals_from_report, RefinerError

        nonexistent = temp_dir / "nonexistent-report.json"

        with pytest.raises(RefinerError):
            load_proposals_from_report(nonexistent)

    def test_handles_empty_proposals(self, temp_dir):
        """Test handling of report with no proposals."""
        from src.analysis.refiner import load_proposals_from_report, RefinerError

        empty_report = temp_dir / "empty-report.json"
        empty_report.write_text(json.dumps({
            "run": {"run_id": "test"},
            "gaps": [],
            "proposals": [],
            "stats": {},
        }))

        with pytest.raises(RefinerError, match="No proposals"):
            load_proposals_from_report(empty_report)

    def test_handles_invalid_proposal_number(self, temp_dir):
        """Test handling of invalid proposal selection."""
        from src.analysis.refiner import load_proposals_from_report

        report_data = {
            "run": {"run_id": "test"},
            "gaps": [],
            "proposals": [
                {
                    "proposal_id": "prop_001",
                    "gap_id": "gap_001",
                    "problem_statement": "Test",
                    "solution_approach": "Test",
                }
            ],
            "stats": {},
        }

        report = temp_dir / "single-proposal.json"
        report.write_text(json.dumps(report_data))

        proposals = load_proposals_from_report(report)
        assert len(proposals) == 1

        # Trying to access proposal #2 (which doesn't exist)
        # This should be handled at the CLI level, but the list access should fail
        with pytest.raises(IndexError):
            _ = proposals[1]  # 0-indexed, so index 1 is proposal #2


class TestRefinementWithProgressCallback:
    """Tests for refinement progress callbacks."""

    def test_refinement_emits_progress_events(
        self,
        sample_report_with_proposals,
        mock_ai_client,
        mock_perplexity_client,
    ):
        """Test that refinement emits progress events."""
        from src.analysis.refiner import ProposalRefiner, load_proposals_from_report
        from src.storage.models import ProgressEvent, ProgressStatus

        proposals = load_proposals_from_report(sample_report_with_proposals)
        original = proposals[0]

        progress_events = []

        def on_progress(event: ProgressEvent):
            progress_events.append(event)

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        refiner.refine(original, num_queries=2, on_progress=on_progress)

        # Should have received progress events
        assert len(progress_events) > 0

        # Check for expected stages
        stages = [e.stage for e in progress_events]
        assert "search" in stages or "analyze" in stages or "refine" in stages

        # Should have started and completed events
        statuses = [e.status for e in progress_events]
        assert ProgressStatus.STARTED in statuses or ProgressStatus.IN_PROGRESS in statuses


@pytest.fixture
def sample_report_with_proposals(temp_dir):
    """Create a sample report for integration tests."""
    report_data = {
        "run": {
            "run_id": "run_fixture_test",
            "status": "completed",
            "sources": ["reddit"],
            "created_at": "2026-01-16T10:00:00",
        },
        "gaps": [
            {
                "gap_id": "gap_fix_001",
                "description": "Test gap",
                "demand_signal": "medium",
                "competitive_landscape": "Test competitors",
                "evidence": {"reddit": ["Test evidence"]},
            }
        ],
        "proposals": [
            {
                "proposal_id": "prop_fix_001",
                "gap_id": "gap_fix_001",
                "product_name": "TestProduct",
                "tagline": "Test tagline",
                "problem_statement": "Test problem statement",
                "solution_approach": "Test solution",
                "target_audience": {"primary": "Test users"},
                "hackathon_scope": "Test MVP",
                "success_criteria": ["Metric 1"],
                "key_features": ["Feature 1"],
                "evidence_refs": ["ref_1"],
                "risks": ["Risk 1"],
                "next_steps": ["Step 1"],
                "confidence_score": 0.75,
            }
        ],
        "stats": {"gaps_found": 1, "proposals_generated": 1},
    }

    json_path = temp_dir / "fixture-report.json"
    json_path.write_text(json.dumps(report_data, indent=2))

    return json_path
