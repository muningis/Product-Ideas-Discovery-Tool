"""Prompt templates for AI analysis pipeline."""

# Default focus context used when no focus is specified
DEFAULT_FOCUS_CONTEXT = "Focus on developer tools, APIs, SDKs, CLI tools, libraries, and technical infrastructure. Target users are software developers and technical teams."

SUMMARIZE_PROMPT = """Analyze the following content from {source} and extract key themes, pain points, and feature requests.

{focus_context}

Content to analyze:
{content}

Respond with a JSON object containing:
{{
  "themes": [
    {{
      "name": "theme name",
      "description": "brief description",
      "frequency": "high/medium/low",
      "examples": ["quote 1", "quote 2"]
    }}
  ],
  "pain_points": [
    {{
      "description": "description of the pain point",
      "severity": "high/medium/low",
      "frequency": "high/medium/low",
      "quotes": ["relevant quote 1", "relevant quote 2"]
    }}
  ],
  "feature_requests": [
    {{
      "description": "what users are asking for",
      "demand": "high/medium/low",
      "quotes": ["relevant quote 1"]
    }}
  ],
  "summary": "2-3 sentence summary of the key insights from this source"
}}

Focus on:
- Product ideas and opportunities
- Problems users are trying to solve
- Gaps in existing solutions
- Recurring complaints or frustrations
- Feature requests or wishes

Be specific and include direct quotes where relevant."""

CROSS_REFERENCE_PROMPT = """Cross-reference the following summaries from different sources to identify common patterns and validate findings.

{focus_context}

Source Summaries:
{summaries}

Analyze these summaries and identify:
1. Themes that appear across multiple sources
2. Pain points mentioned in more than one place
3. Feature requests or needs that are consistent
4. Contradictions or inconsistencies between sources

Respond with a JSON object:
{{
  "common_patterns": [
    {{
      "pattern": "description of the pattern",
      "sources": ["source1", "source2"],
      "evidence": {{
        "source1": "supporting evidence from source1",
        "source2": "supporting evidence from source2"
      }},
      "strength": "strong/moderate/weak"
    }}
  ],
  "validated_pain_points": [
    {{
      "description": "pain point description",
      "sources": ["source1", "source2"],
      "evidence": {{}},
      "confidence": "high/medium/low"
    }}
  ],
  "contradictions": [
    {{
      "topic": "what the contradiction is about",
      "source1_view": "what source1 says",
      "source2_view": "what source2 says"
    }}
  ],
  "unique_insights": [
    {{
      "source": "source name",
      "insight": "unique insight from this source",
      "relevance": "why this might still be valuable"
    }}
  ]
}}

Prioritize patterns that appear in 2+ sources as they are more likely to represent real market signals."""

VALIDATE_PROMPT = """Validate the following findings against the original evidence and assign confidence scores.

Findings to validate:
{findings}

Original evidence by source:
{evidence}

For each finding, assess:
1. Is there sufficient evidence to support the claim?
2. Are the quotes/examples representative or cherry-picked?
3. Could there be alternative explanations?
4. How consistent is the evidence across sources?

Respond with a JSON object:
{{
  "validated_findings": [
    {{
      "finding": "the original finding",
      "confidence": "high/medium/low",
      "supporting_evidence": ["evidence 1", "evidence 2"],
      "concerns": ["any concerns about this finding"],
      "recommendation": "include/flag/exclude"
    }}
  ],
  "flagged_items": [
    {{
      "finding": "finding that needs review",
      "reason": "why it was flagged",
      "missing_evidence": "what evidence would be needed"
    }}
  ],
  "validation_summary": {{
    "high_confidence_count": 0,
    "medium_confidence_count": 0,
    "low_confidence_count": 0,
    "excluded_count": 0
  }}
}}

Be rigorous - it's better to flag uncertain findings than to include weak claims."""

GAP_ANALYSIS_PROMPT = """Based on the validated findings, identify market gaps and unmet needs.

{focus_context}

Validated Findings:
{validated_findings}

Market Context:
- Consider existing solutions and their shortcomings
- Look for underserved user segments

Identify market gaps by analyzing:
1. Pain points without adequate solutions
2. Features users want but can't find
3. User segments being ignored
4. Problems that existing products solve poorly

Respond with a JSON object:
{{
  "market_gaps": [
    {{
      "gap_id": "gap_001",
      "title": "short descriptive title",
      "description": "detailed description of the market gap",
      "demand_signal": "high/medium/low",
      "target_users": "who would benefit from a solution",
      "existing_solutions": ["current alternatives and their weaknesses"],
      "competitive_landscape": "analysis of current market",
      "evidence": {{
        "producthunt": ["relevant quote"],
        "reddit": ["relevant quote"],
        "twitter": ["relevant quote"],
        "hackernews": ["relevant quote"]
      }},
      "opportunity_size": "large/medium/small",
      "difficulty": "high/medium/low"
    }}
  ],
  "summary": {{
    "total_gaps": 0,
    "high_demand_gaps": 0,
    "key_insight": "most important finding from this analysis"
  }}
}}

Prioritize gaps with:
- High demand signal (mentioned across multiple sources)
- Clear pain point that existing solutions don't address
- Viable opportunity for a new product"""

PROPOSAL_PROMPT = """Generate a detailed product proposal for the following market gap:

{focus_context}

Market Gap:
{gap}

Create a product proposal that:
1. Clearly articulates the problem
2. Proposes a specific solution approach
3. References the evidence supporting demand
4. Considers competitive positioning

Respond with a JSON object:
{{
  "proposal_id": "prop_001",
  "gap_id": "{gap_id}",
  "product_name": "suggested product name",
  "tagline": "one-line description",
  "problem_statement": "clear description of the problem being solved",
  "solution_approach": "how the product would solve this problem",
  "key_features": [
    {{
      "feature": "feature name",
      "description": "what it does",
      "addresses": "which pain point it addresses"
    }}
  ],
  "target_audience": {{
    "primary": "main user segment",
    "secondary": "other potential users",
    "user_persona": "brief persona description"
  }},
  "competitive_advantage": "why this would be better than alternatives",
  "evidence_summary": {{
    "demand_indicators": ["evidence of demand"],
    "pain_point_quotes": ["relevant user quotes"],
    "source_count": 0
  }},
  "risks": ["potential risks or challenges"],
  "next_steps": ["recommended validation steps"],
  "confidence_score": "high/medium/low"
}}

Focus on creating an actionable proposal that could be validated through user research."""
