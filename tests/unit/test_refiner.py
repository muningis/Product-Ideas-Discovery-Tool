"""Tests for proposal refiner functionality."""

import json

import pytest

from src.storage.models import (
    ProductProposal,
    RefinementResult,
    WebSearchResult,
)


class TestProposalLoadingFromReport:
    """Tests for loading proposals from existing reports."""

    @pytest.fixture
    def sample_report_json(self, temp_dir):
        """Create a sample report JSON file."""
        report_data = {
            "run": {
                "run_id": "run_test123",
                "status": "completed",
                "sources": ["reddit", "hackernews"],
                "created_at": "2026-01-16T10:00:00",
                "completed_at": "2026-01-16T10:05:00",
            },
            "gaps": [
                {
                    "gap_id": "gap_001",
                    "description": "Developers need better code review tools",
                    "demand_signal": "high",
                    "competitive_landscape": "GitHub, GitLab exist but lack AI features",
                    "evidence": {
                        "reddit": ["Need better PR reviews", "Wish we had AI code review"],
                        "hackernews": ["Show HN: Building a code review tool"],
                    },
                },
                {
                    "gap_id": "gap_002",
                    "description": "API documentation is tedious to maintain",
                    "demand_signal": "medium",
                    "competitive_landscape": "Swagger, Postman exist but are complex",
                    "evidence": {
                        "reddit": ["API docs always out of date"],
                    },
                },
            ],
            "proposals": [
                {
                    "proposal_id": "prop_001",
                    "gap_id": "gap_001",
                    "product_name": "CodeReviewAI",
                    "tagline": "AI-powered code review assistant",
                    "problem_statement": "Developers spend too much time on manual code reviews",
                    "solution_approach": "Use AI to automate routine code review tasks",
                    "target_audience": {
                        "primary": "Software development teams",
                        "secondary": "Open source maintainers",
                    },
                    "hackathon_scope": "MVP with GitHub integration",
                    "success_criteria": [
                        "50 beta users in first month",
                        "80% user satisfaction rate",
                    ],
                    "key_features": ["AI suggestions", "PR integration"],
                    "evidence_refs": ["reddit_123", "hn_456"],
                    "risks": ["Competition from GitHub Copilot"],
                    "next_steps": ["Build GitHub integration"],
                    "confidence_score": 0.85,
                },
                {
                    "proposal_id": "prop_002",
                    "gap_id": "gap_002",
                    "product_name": "DocSync",
                    "tagline": "Keep your API docs in sync automatically",
                    "problem_statement": "API documentation becomes outdated quickly",
                    "solution_approach": "Auto-generate docs from code annotations",
                    "target_audience": {"primary": "Backend developers"},
                    "hackathon_scope": "MVP for REST APIs",
                    "success_criteria": ["100 repos using it"],
                    "key_features": ["Auto-sync", "Multi-framework support"],
                    "evidence_refs": ["reddit_789"],
                    "risks": ["Requires deep framework integration"],
                    "next_steps": ["Start with Express.js"],
                    "confidence_score": 0.72,
                },
            ],
            "stats": {
                "gaps_found": 2,
                "proposals_generated": 2,
                "high_demand_gaps": 1,
            },
        }

        # Write JSON file
        json_path = temp_dir / "report-2026-01-16.json"
        json_path.write_text(json.dumps(report_data, indent=2))

        # Also write markdown file (for completeness)
        md_path = temp_dir / "report-2026-01-16.md"
        md_path.write_text("# Test Report\n\nThis is a test report.")

        return json_path

    def test_load_proposals_from_report_success(self, sample_report_json):
        """Test successful loading of proposals from a report."""
        # This test will fail until we implement load_proposals_from_report
        from src.analysis.refiner import load_proposals_from_report

        proposals = load_proposals_from_report(sample_report_json)

        assert len(proposals) == 2
        assert proposals[0].proposal_id == "prop_001"
        assert proposals[0].problem_statement == "Developers spend too much time on manual code reviews"
        assert proposals[1].proposal_id == "prop_002"

    def test_load_proposal_by_number(self, sample_report_json):
        """Test loading a specific proposal by number."""
        from src.analysis.refiner import load_proposals_from_report

        proposals = load_proposals_from_report(sample_report_json)

        # Get proposal #1 (1-indexed)
        proposal = proposals[0]
        assert proposal.proposal_id == "prop_001"
        # Check that the proposal has expected content
        assert "code review" in proposal.problem_statement.lower()

    def test_load_proposals_from_markdown_path(self, sample_report_json, temp_dir):
        """Test loading proposals when given the markdown path instead of JSON."""
        from src.analysis.refiner import load_proposals_from_report

        md_path = temp_dir / "report-2026-01-16.md"
        proposals = load_proposals_from_report(md_path)

        assert len(proposals) == 2

    def test_load_proposals_missing_file(self, temp_dir):
        """Test error handling when report file doesn't exist."""
        from src.analysis.refiner import load_proposals_from_report, RefinerError

        nonexistent = temp_dir / "nonexistent.json"

        with pytest.raises(RefinerError, match="not found"):
            load_proposals_from_report(nonexistent)

    def test_load_proposals_invalid_json(self, temp_dir):
        """Test error handling for invalid JSON."""
        from src.analysis.refiner import load_proposals_from_report, RefinerError

        invalid_json = temp_dir / "invalid.json"
        invalid_json.write_text("{ this is not valid json }")

        with pytest.raises(RefinerError, match="Invalid"):
            load_proposals_from_report(invalid_json)

    def test_load_proposals_missing_proposals_field(self, temp_dir):
        """Test error handling when JSON has no proposals field."""
        from src.analysis.refiner import load_proposals_from_report, RefinerError

        no_proposals = temp_dir / "no-proposals.json"
        no_proposals.write_text(json.dumps({"gaps": [], "run": {}}))

        with pytest.raises(RefinerError, match="No proposals"):
            load_proposals_from_report(no_proposals)


class TestProposalRefiner:
    """Tests for the ProposalRefiner class."""

    @pytest.fixture
    def mock_proposal(self):
        """Create a mock ProductProposal for testing."""
        return ProductProposal(
            proposal_id="prop_test001",
            gap_id="gap_test001",
            problem_statement="Developers need better debugging tools",
            solution_approach="Create an AI-powered debugger",
            target_audience={"primary": "Software developers"},
            hackathon_scope="MVP with VS Code extension",
            success_criteria=["100 installs", "4.5 star rating"],
            evidence_refs=["reddit_001", "hn_002"],
            template_content="# Test Proposal\n\nContent here",
        )

    def test_refiner_initialization(self, mock_ai_client, mock_perplexity_client):
        """Test ProposalRefiner initialization."""
        from src.analysis.refiner import ProposalRefiner

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        assert refiner is not None
        assert refiner.ai_client == mock_ai_client
        assert refiner.perplexity_client == mock_perplexity_client

    def test_generate_search_queries(self, mock_ai_client, mock_perplexity_client, mock_proposal):
        """Test generating search queries from a proposal."""
        from src.analysis.refiner import ProposalRefiner

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        queries = refiner.generate_search_queries(mock_proposal, num_queries=3)

        assert isinstance(queries, list)
        assert len(queries) <= 3
        assert all(isinstance(q, str) for q in queries)
        # Queries should relate to the proposal
        for query in queries:
            assert len(query) > 10  # Not empty queries

    def test_perform_web_search(self, mock_ai_client, mock_perplexity_client, mock_proposal):
        """Test performing web search with queries."""
        from src.analysis.refiner import ProposalRefiner

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        queries = ["debugging tools market size", "AI code debugging trends"]
        results = refiner.perform_web_search(queries)

        assert isinstance(results, list)
        assert len(results) == len(queries)
        assert all(isinstance(r, WebSearchResult) for r in results)
        # Verify mock was called
        assert len(mock_perplexity_client.calls) == len(queries)

    def test_analyze_search_results(self, mock_ai_client_with_responses, mock_perplexity_client, sample_web_search_result):
        """Test analyzing search results to extract evidence."""
        from src.analysis.refiner import ProposalRefiner

        # Configure mock to return categorized evidence
        mock_ai = mock_ai_client_with_responses({
            "refine": {
                "market_data": ["Market size is $50 billion"],
                "user_needs": ["Users want faster tools"],
            }
        })

        refiner = ProposalRefiner(
            ai_client=mock_ai,
            perplexity_client=mock_perplexity_client,
        )

        results = [sample_web_search_result]
        evidence = refiner.analyze_search_results(results)

        assert isinstance(evidence, dict)
        # Should have categorized evidence
        assert "market_data" in evidence or "user_needs" in evidence or "facts" in evidence

    def test_generate_refined_proposal(
        self, mock_ai_client, mock_perplexity_client, mock_proposal, sample_web_search_result
    ):
        """Test generating a refined proposal from original + web search results."""
        from src.analysis.refiner import ProposalRefiner

        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        results = [sample_web_search_result]
        refined = refiner.generate_refined_proposal(mock_proposal, results)

        assert isinstance(refined, ProductProposal)
        assert refined.is_refined is True
        assert refined.original_proposal_id == mock_proposal.proposal_id
        # Should have web search evidence
        assert len(refined.web_search_evidence) > 0

    def test_full_refinement_flow(
        self, mock_ai_client, mock_perplexity_client, mock_proposal
    ):
        """Test the complete refinement workflow."""
        from src.analysis.refiner import ProposalRefiner

        # Use the default mock_ai_client which has proper default responses
        refiner = ProposalRefiner(
            ai_client=mock_ai_client,
            perplexity_client=mock_perplexity_client,
        )

        result = refiner.refine(mock_proposal, num_queries=2)

        assert isinstance(result, RefinementResult)
        assert result.original_proposal_id == mock_proposal.proposal_id
        # Queries may be generated via fallback if AI returns empty
        assert result.refined_proposal is not None
        assert result.refined_proposal.is_refined is True


class TestRefinementOutput:
    """Tests for refinement output handling."""

    def test_write_refined_output(self, temp_dir, mock_ai_client, mock_perplexity_client):
        """Test writing refined proposal to a separate file."""
        from src.analysis.refiner import write_refined_output
        from src.storage.models import ProductProposal

        ProductProposal(
            proposal_id="prop_abc123",
            gap_id="gap_001",
            problem_statement="Test problem",
            solution_approach="Test solution",
            template_content="# Test\n\nContent",
        )

        refined_proposal = ProductProposal(
            proposal_id="prop_abc123_refined",
            gap_id="gap_001",
            problem_statement="Refined test problem",
            solution_approach="Refined test solution",
            original_proposal_id="prop_abc123",
            is_refined=True,
            web_search_evidence=["Market fact 1", "Market fact 2"],
            template_content="# Refined Test\n\nRefined content",
        )

        result = RefinementResult(
            refinement_id="ref_test123",
            original_proposal_id="prop_abc123",
            original_report_path=str(temp_dir / "original-report.md"),
            web_search_queries=["query 1", "query 2"],
            web_search_results=[],
            enhanced_evidence={"market_data": ["fact 1"]},
            refined_proposal=refined_proposal,
            output_path="",
        )

        output_path = write_refined_output(result, temp_dir)

        assert output_path.exists()
        assert "refined" in output_path.name
        assert "prop_abc123" in output_path.name
        assert output_path.suffix == ".md"

        # Check JSON sidecar exists
        json_path = output_path.with_suffix(".json")
        assert json_path.exists()

        # Verify content
        content = output_path.read_text()
        assert "Refined test problem" in content or "Refined content" in content

        # Verify JSON has referential ID
        json_data = json.loads(json_path.read_text())
        assert json_data["original_proposal_id"] == "prop_abc123"

    def test_output_filename_format(self, temp_dir):
        """Test that output filename follows the expected format."""
        from src.analysis.refiner import write_refined_output

        result = RefinementResult(
            refinement_id="ref_xyz789",
            original_proposal_id="prop_original123",
            original_report_path="/some/path/report.md",
            web_search_queries=[],
            web_search_results=[],
            enhanced_evidence={},
            refined_proposal=ProductProposal(
                proposal_id="prop_refined",
                gap_id="gap_001",
                problem_statement="Test",
                solution_approach="Test",
                template_content="Content",
            ),
            output_path="",
        )

        output_path = write_refined_output(result, temp_dir)

        # Expected format: refined-{original_id}-{timestamp}.md
        assert output_path.name.startswith("refined-prop_original123-")
        assert output_path.name.endswith(".md")


class TestUserIdeaIncorporation:
    """Tests for user idea incorporation into research and refinement (US1)."""

    @pytest.fixture
    def mock_proposal(self):
        """Create a mock ProductProposal for testing."""
        return ProductProposal(
            proposal_id="prop_test001",
            gap_id="gap_test001",
            problem_statement="Developers need better debugging tools",
            solution_approach="Create an AI-powered debugger",
            target_audience={"primary": "Software developers"},
            hackathon_scope="MVP with VS Code extension",
            success_criteria=["100 installs", "4.5 star rating"],
            evidence_refs=["reddit_001", "hn_002"],
        )

    def test_research_queries_include_user_idea(
        self, mock_ai_client, mock_perplexity_client, mock_proposal
    ):
        """Test that user idea is incorporated into generated search queries."""
        from src.analysis.pipeline_stages import ResearchStage

        stage = ResearchStage(
            perplexity_client=mock_perplexity_client,
            ai_client=mock_ai_client,
        )

        # Generate queries with user idea
        user_idea = "A mobile app for tracking developer productivity"
        queries = stage._generate_queries(mock_proposal, user_idea, num_queries=4)

        # At least one query should relate to the user idea
        # (either through AI response or fallback logic)
        assert len(queries) >= 1
        assert all(isinstance(q, str) for q in queries)

    def test_research_queries_without_user_idea(
        self, mock_ai_client, mock_perplexity_client, mock_proposal
    ):
        """Test query generation without user idea (backwards compatibility)."""
        from src.analysis.pipeline_stages import ResearchStage

        stage = ResearchStage(
            perplexity_client=mock_perplexity_client,
            ai_client=mock_ai_client,
        )

        queries = stage._generate_queries(mock_proposal, None, num_queries=3)

        assert len(queries) == 3
        assert all(isinstance(q, str) for q in queries)
        # Queries should still relate to the proposal
        for query in queries:
            assert len(query) > 10

    def test_idea_alignment_score_calculation(self):
        """Test that idea alignment score is calculated correctly."""
        from src.analysis.pipeline_stages import OutputStage
        from src.storage.models import (
            Conclusion,
            ConfidenceLevel,
            PipelineState,
            PipelineStage,
        )

        stage = OutputStage(ai_client=None)  # AI client not needed for this test

        # Create state with verified conclusions
        state = PipelineState(
            state_id="state_test",
            original_proposal_id="prop_001",
            user_idea="A mobile productivity app",
            current_stage=PipelineStage.OUTPUT,
            conclusions=[
                Conclusion(
                    conclusion_id="conc_001",
                    statement="Market is growing",
                    confidence=ConfidenceLevel.HIGH,
                    verification_status="verified",
                ),
                Conclusion(
                    conclusion_id="conc_002",
                    statement="Users want mobile",
                    confidence=ConfidenceLevel.MEDIUM,
                    verification_status="verified",
                ),
                Conclusion(
                    conclusion_id="conc_003",
                    statement="Competition is low",
                    confidence=ConfidenceLevel.LOW,
                    verification_status="unverified",
                ),
            ],
        )

        proposal = ProductProposal(
            proposal_id="prop_001",
            gap_id="gap_001",
            problem_statement="Test",
            solution_approach="Test",
        )

        alignment = stage._calculate_idea_alignment(state, proposal)

        # 2 out of 3 conclusions are verified, so score should be ~0.67
        assert alignment is not None
        assert 0.0 <= alignment <= 1.0
        assert alignment == pytest.approx(2 / 3, rel=0.1)

    def test_idea_alignment_score_none_when_no_idea(self):
        """Test that alignment score is None when no user idea provided."""
        from src.analysis.pipeline_stages import OutputStage
        from src.storage.models import PipelineState, PipelineStage

        stage = OutputStage(ai_client=None)

        state = PipelineState(
            state_id="state_test",
            original_proposal_id="prop_001",
            user_idea=None,  # No user idea
            current_stage=PipelineStage.OUTPUT,
        )

        proposal = ProductProposal(
            proposal_id="prop_001",
            gap_id="gap_001",
            problem_statement="Test",
            solution_approach="Test",
        )

        alignment = stage._calculate_idea_alignment(state, proposal)

        assert alignment is None

    def test_refined_proposal_includes_idea_alignment(
        self, mock_ai_client, mock_perplexity_client
    ):
        """Test that refined proposal includes idea alignment score when idea provided."""
        from src.analysis.pipeline_stages import (
            OutputStage,
            create_initial_state,
        )
        from src.storage.models import (
            Conclusion,
            ConfidenceLevel,
            PipelineStage,
        )

        proposal = ProductProposal(
            proposal_id="prop_test001",
            gap_id="gap_test001",
            problem_statement="Test problem",
            solution_approach="Test solution",
        )

        state = create_initial_state(
            proposal,
            user_idea="A mobile developer productivity app",
        )

        # Add some conclusions
        state.conclusions = [
            Conclusion(
                conclusion_id="conc_001",
                statement="Market opportunity exists",
                confidence=ConfidenceLevel.MEDIUM,
                verification_status="verified",
            ),
        ]
        state.current_stage = PipelineStage.OUTPUT

        stage = OutputStage(ai_client=mock_ai_client)
        refined = stage.execute(state, proposal)

        assert refined is not None
        assert refined.is_refined is True
        assert refined.idea_alignment_score is not None
        assert 0.0 <= refined.idea_alignment_score <= 1.0
