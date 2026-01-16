"""Unit tests for report renderer."""

from pathlib import Path

from src.output.renderer import (
    REQUIRED_PLACEHOLDERS,
    ALL_VALID_PLACEHOLDERS,
    validate_template,
    check_unreplaced_placeholders,
)


class TestValidateTemplate:
    """Tests for validate_template function."""

    def test_valid_template_with_all_required(self, tmp_path: Path) -> None:
        """Template with all required placeholders passes validation."""
        template_content = """# Proposal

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
        template_file = tmp_path / "template.md"
        template_file.write_text(template_content)

        errors = validate_template(template_file)

        assert errors == []

    def test_missing_required_placeholder(self, tmp_path: Path) -> None:
        """Template missing a required placeholder returns error."""
        template_content = """# Proposal

## Problem
{{problem}}

## Solution
{{solution}}

## Target
{{target_audience}}
"""
        template_file = tmp_path / "template.md"
        template_file.write_text(template_content)

        errors = validate_template(template_file)

        assert len(errors) == 2
        assert any("{{hackathon_scope}}" in e for e in errors)
        assert any("{{success_criteria}}" in e for e in errors)

    def test_nonexistent_template(self, tmp_path: Path) -> None:
        """Non-existent template file returns error."""
        template_file = tmp_path / "nonexistent.md"

        errors = validate_template(template_file)

        assert len(errors) == 1
        assert "not found" in errors[0]

    def test_template_with_extra_placeholders(self, tmp_path: Path) -> None:
        """Template with extra valid placeholders still passes."""
        template_content = """# {{product_name}}

> {{tagline}}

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

## Features
{{features}}

## Evidence
{{evidence}}
"""
        template_file = tmp_path / "template.md"
        template_file.write_text(template_content)

        errors = validate_template(template_file)

        assert errors == []


class TestCheckUnreplacedPlaceholders:
    """Tests for check_unreplaced_placeholders function."""

    def test_no_unreplaced_placeholders(self) -> None:
        """Content without placeholders returns empty list."""
        content = """# My Proposal

This is a fully rendered proposal with no placeholders.
The problem is clearly defined.
"""
        result = check_unreplaced_placeholders(content)

        assert result == []

    def test_single_unreplaced_placeholder(self) -> None:
        """Single unreplaced placeholder is detected."""
        content = """# My Proposal

The problem is: {{problem}}
"""
        result = check_unreplaced_placeholders(content)

        assert len(result) == 1
        assert "{{problem}}" in result

    def test_multiple_unreplaced_placeholders(self) -> None:
        """Multiple unreplaced placeholders are detected."""
        content = """# {{product_name}}

> {{tagline}}

The problem is: {{problem}}
"""
        result = check_unreplaced_placeholders(content)

        assert len(result) == 3
        assert "{{product_name}}" in result
        assert "{{tagline}}" in result
        assert "{{problem}}" in result

    def test_duplicate_placeholders_returned_once(self) -> None:
        """Same placeholder appearing multiple times is returned once."""
        content = """# Proposal

{{problem}} is the main issue.

As we mentioned, {{problem}} needs to be solved.
"""
        result = check_unreplaced_placeholders(content)

        assert len(result) == 1
        assert "{{problem}}" in result

    def test_invalid_placeholder_pattern_ignored(self) -> None:
        """Invalid placeholder patterns are not detected."""
        content = """# Proposal

This {{123invalid}} is not a valid placeholder.
Neither is {{ spaced }}.
Nor {single_brace}.
"""
        result = check_unreplaced_placeholders(content)

        assert result == []

    def test_valid_placeholder_pattern(self) -> None:
        """Valid placeholder patterns are detected."""
        content = """{{a}} {{abc}} {{a_b}} {{a1}} {{ABC}} {{_underscore}}"""

        result = check_unreplaced_placeholders(content)

        # Should detect valid patterns (start with letter or underscore)
        assert "{{a}}" in result
        assert "{{abc}}" in result
        assert "{{a_b}}" in result
        assert "{{a1}}" in result
        assert "{{ABC}}" in result
        assert "{{_underscore}}" in result


class TestRequiredPlaceholders:
    """Tests for required placeholders constant."""

    def test_required_placeholders_count(self) -> None:
        """Should have exactly 5 required placeholders."""
        assert len(REQUIRED_PLACEHOLDERS) == 5

    def test_required_placeholders_contents(self) -> None:
        """Required placeholders should include the 5 core sections."""
        assert "{{problem}}" in REQUIRED_PLACEHOLDERS
        assert "{{solution}}" in REQUIRED_PLACEHOLDERS
        assert "{{target_audience}}" in REQUIRED_PLACEHOLDERS
        assert "{{hackathon_scope}}" in REQUIRED_PLACEHOLDERS
        assert "{{success_criteria}}" in REQUIRED_PLACEHOLDERS

    def test_all_valid_placeholders_includes_required(self) -> None:
        """All required placeholders should be in the valid list."""
        for placeholder in REQUIRED_PLACEHOLDERS:
            assert placeholder in ALL_VALID_PLACEHOLDERS
