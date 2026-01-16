"""AI module for Claude API interactions."""

from .client import AIClient, AIError
from .prompts import (
    CROSS_REFERENCE_PROMPT,
    GAP_ANALYSIS_PROMPT,
    PROPOSAL_PROMPT,
    SUMMARIZE_PROMPT,
    VALIDATE_PROMPT,
)

__all__ = [
    "AIClient",
    "AIError",
    "SUMMARIZE_PROMPT",
    "CROSS_REFERENCE_PROMPT",
    "VALIDATE_PROMPT",
    "GAP_ANALYSIS_PROMPT",
    "PROPOSAL_PROMPT",
]
