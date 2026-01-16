"""Unit tests for proposal generator."""

import warnings
import pytest

from src.ai.client import MockAIClient
from src.analysis.proposal_generator import ProposalGenerator
from src.storage.models import DemandSignal, MarketGap


@pytest.fixture
def mock_ai_client() -> MockAIClient:
    """Create mock AI client with proposal response."""
    return MockAIClient(
        responses={
            "proposal": {
                "proposal_id": "prop_test_001",
                "gap_id": "gap_001",
                "product_name": "TestProduct",
                "tagline": "A test product tagline",
                "problem_statement": "Users struggle with testing their code effectively",
                "solution_approach": "An AI-powered testing assistant",
                "key_features": [
                    {
                        "feature": "Auto-test generation",
                        "description": "Generates tests automatically",
                        "addresses": "Test coverage gaps",
                    }
                ],
                "target_audience": {
                    "primary": "Software developers",
                    "secondary": "QA engineers",
                    "user_persona": "A busy developer who needs more tests",
                },
                "hackathon_scope": "MVP with basic test generation for Python",
                "success_criteria": [
                    "Generate tests for 10 functions",
                    "80% test passing rate",
                    "5 positive user reviews",
                ],
                "competitive_advantage": "Faster and more accurate than existing tools",
                "evidence_summary": {
                    "demand_indicators": ["High search volume for test automation"],
                    "pain_point_quotes": ["I spend too much time writing tests"],
                    "source_count": 3,
                },
                "risks": ["AI may generate incorrect tests"],
                "next_steps": ["Validate with 10 beta users"],
                "confidence_score": "high",
            }
        }
    )


@pytest.fixture
def sample_gap() -> MarketGap:
    """Create sample market gap for testing."""
    return MarketGap(
        gap_id="gap_001",
        description="Developers lack efficient automated testing tools",
        demand_signal=DemandSignal.HIGH,
        competitive_landscape="Few comprehensive AI-powered solutions exist",
        evidence={"reddit": ["I need better testing tools"]},
    )


class TestProposalGeneratorTemplate:
    """Tests for template variable replacement."""

    def test_all_required_placeholders_replaced(
        self, mock_ai_client: MockAIClient, sample_gap: MarketGap
    ) -> None:
        """All required template placeholders should be replaced."""
        generator = ProposalGenerator(ai_client=mock_ai_client)

        proposal = generator.generate_proposal(sample_gap)

        # Check that required sections have content
        content = proposal.template_content

        # Problem should be replaced (not contain placeholder)
        assert "{{problem}}" not in content
        assert "Users struggle with testing" in content

        # Solution should be replaced
        assert "{{solution}}" not in content
        assert "AI-powered testing assistant" in content

        # Target audience should be replaced
        assert "{{target_audience}}" not in content
        assert "Software developers" in content

        # Hackathon scope should be replaced
        assert "{{hackathon_scope}}" not in content
        assert "MVP with basic test generation" in content

        # Success criteria should be replaced
        assert "{{success_criteria}}" not in content
        assert "Generate tests for 10 functions" in content

    def test_optional_placeholders_replaced(
        self, mock_ai_client: MockAIClient, sample_gap: MarketGap
    ) -> None:
        """Optional template placeholders should also be replaced."""
        generator = ProposalGenerator(ai_client=mock_ai_client)

        proposal = generator.generate_proposal(sample_gap)
        content = proposal.template_content

        # Product name should be replaced
        assert "{{product_name}}" not in content
        assert "TestProduct" in content

        # Tagline should be replaced
        assert "{{tagline}}" not in content

        # Features should be replaced
        assert "{{features}}" not in content
        assert "Auto-test generation" in content

        # Evidence should be replaced
        assert "{{evidence}}" not in content

        # Risks should be replaced
        assert "{{risks}}" not in content

        # Next steps should be replaced
        assert "{{next_steps}}" not in content

        # Confidence score should be replaced
        assert "{{confidence_score}}" not in content

    def test_no_unreplaced_placeholders(
        self, mock_ai_client: MockAIClient, sample_gap: MarketGap
    ) -> None:
        """Generated proposal should have no unreplaced placeholders."""
        from src.output.renderer import check_unreplaced_placeholders

        generator = ProposalGenerator(ai_client=mock_ai_client)

        proposal = generator.generate_proposal(sample_gap)
        unreplaced = check_unreplaced_placeholders(proposal.template_content)

        assert unreplaced == [], f"Found unreplaced placeholders: {unreplaced}"

    def test_warning_on_unreplaced_placeholder(self, sample_gap: MarketGap) -> None:
        """Warning should be emitted if placeholder cannot be replaced."""
        # Create a mock client that returns minimal data
        minimal_mock = MockAIClient(
            responses={
                "proposal": {
                    "proposal_id": "prop_001",
                    "gap_id": "gap_001",
                    # Missing most fields
                }
            }
        )

        # Use a custom template with a placeholder that won't be filled
        custom_template = """# {{product_name}}

{{unknown_placeholder}}

## Problem
{{problem}}

## Solution
{{solution}}

## Target
{{target_audience}}

## Scope
{{hackathon_scope}}

## Success
{{success_criteria}}
"""
        generator = ProposalGenerator(ai_client=minimal_mock)
        generator.template = custom_template

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            generator.generate_proposal(sample_gap)

            # Check that a warning was raised about unreplaced placeholder
            warning_messages = [str(warning.message) for warning in w]
            assert any("unreplaced placeholders" in msg for msg in warning_messages)


class TestProposalGeneratorFields:
    """Tests for ProductProposal field population."""

    def test_proposal_has_hackathon_scope(
        self, mock_ai_client: MockAIClient, sample_gap: MarketGap
    ) -> None:
        """Generated proposal should have hackathon_scope field."""
        generator = ProposalGenerator(ai_client=mock_ai_client)

        proposal = generator.generate_proposal(sample_gap)

        assert proposal.hackathon_scope
        assert "MVP" in proposal.hackathon_scope

    def test_proposal_has_success_criteria(
        self, mock_ai_client: MockAIClient, sample_gap: MarketGap
    ) -> None:
        """Generated proposal should have success_criteria field."""
        generator = ProposalGenerator(ai_client=mock_ai_client)

        proposal = generator.generate_proposal(sample_gap)

        assert proposal.success_criteria
        assert len(proposal.success_criteria) >= 1
        assert any("10 functions" in c for c in proposal.success_criteria)

    def test_proposal_has_target_audience(
        self, mock_ai_client: MockAIClient, sample_gap: MarketGap
    ) -> None:
        """Generated proposal should have target_audience field."""
        generator = ProposalGenerator(ai_client=mock_ai_client)

        proposal = generator.generate_proposal(sample_gap)

        assert proposal.target_audience
        assert "primary" in proposal.target_audience
        assert "Software developers" in proposal.target_audience["primary"]

    def test_default_success_criteria_when_missing(
        self, sample_gap: MarketGap
    ) -> None:
        """Default success criteria should be used when AI doesn't provide them."""
        mock_client = MockAIClient(
            responses={
                "proposal": {
                    "proposal_id": "prop_001",
                    "gap_id": "gap_001",
                    "problem_statement": "Test problem",
                    "solution_approach": "Test solution",
                    # No success_criteria
                }
            }
        )

        generator = ProposalGenerator(ai_client=mock_client)
        proposal = generator.generate_proposal(sample_gap)

        # Should have default criteria
        assert proposal.success_criteria
        assert len(proposal.success_criteria) == 3
        assert any("beta users" in c for c in proposal.success_criteria)

    def test_default_hackathon_scope_when_missing(
        self, sample_gap: MarketGap
    ) -> None:
        """Default hackathon scope should be generated when AI doesn't provide it."""
        mock_client = MockAIClient(
            responses={
                "proposal": {
                    "proposal_id": "prop_001",
                    "gap_id": "gap_001",
                    "problem_statement": "Test problem",
                    "solution_approach": "Build a testing framework",
                    # No hackathon_scope
                }
            }
        )

        generator = ProposalGenerator(ai_client=mock_client)
        proposal = generator.generate_proposal(sample_gap)

        # Should have default scope based on solution
        assert proposal.hackathon_scope
        assert "MVP" in proposal.hackathon_scope
