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
5. Defines a realistic hackathon-scoped MVP
6. Sets measurable success criteria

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
  "hackathon_scope": "specific MVP scope achievable in a hackathon timeframe (24-48 hours) - what will be built and what is explicitly out of scope",
  "success_criteria": [
    "specific measurable criterion 1 (e.g., X users sign up)",
    "specific measurable criterion 2 (e.g., Y% satisfaction rate)",
    "specific measurable criterion 3 (e.g., Z positive user interviews)"
  ],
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

REFINE_PROPOSAL_PROMPT = """Refine this product proposal using additional market research data from web search.

{focus_context}

Original Proposal:
- Problem: {problem_statement}
- Solution: {solution_approach}
- Target Audience: {target_audience}
- Hackathon Scope: {hackathon_scope}
- Original Success Criteria: {success_criteria}

Additional Market Research (from web search):
{web_search_evidence}

Sources Cited:
{citations}

Create a refined proposal that:
1. Strengthens the problem statement with validated market data
2. Confirms or adjusts the target audience based on research
3. Updates success criteria with industry benchmarks
4. Incorporates the most relevant market insights

Respond with a JSON object:
{{
  "problem_statement": "refined problem statement with market context and data",
  "solution_approach": "refined solution approach with competitive positioning",
  "target_audience": {{
    "primary": "main user segment with market validation",
    "secondary": "secondary segment if applicable",
    "market_size": "estimated addressable market if found"
  }},
  "hackathon_scope": "refined MVP scope for hackathon timeframe",
  "success_criteria": [
    "criterion 1 with specific benchmark",
    "criterion 2 with measurable target",
    "criterion 3 based on industry standards"
  ],
  "key_evidence": [
    "most important market data point 1",
    "most important market data point 2",
    "most important market data point 3"
  ],
  "competitive_insight": "key insight about the competitive landscape",
  "confidence_score": 0.0
}}

Ensure all claims are grounded in the provided market research data."""

SEARCH_QUERY_GENERATION_PROMPT = """Generate web search queries to validate and enhance this product proposal.

Product Proposal:
- Problem: {problem_statement}
- Solution: {solution_approach}
- Target Users: {target_audience}

Generate {num_queries} specific search queries that would help find:
1. Market size and growth data for this space
2. Competitor analysis and existing solutions
3. User needs validation and pain points
4. Industry trends and future outlook

Respond with a JSON object:
{{
  "queries": [
    "specific search query 1",
    "specific search query 2",
    "specific search query 3"
  ]
}}

Each query should be specific enough to return actionable market research data.
Avoid generic queries - be specific to the problem domain."""

# Enhanced refinement pipeline prompts

VERIFICATION_QUERIES_PROMPT = """Generate verification search queries for the following conclusions to test their validity.

Conclusions to verify:
{conclusions}

For each conclusion, generate queries that would help:
1. CONFIRM the conclusion with additional evidence
2. CHALLENGE the conclusion by finding counter-evidence or alternative explanations

This is critical: We want to avoid confirmation bias. Generate queries that could potentially DISPROVE the conclusions, not just confirm them.

Respond with a JSON object:
{{
  "verification_queries": [
    {{
      "conclusion_id": "conc_001",
      "confirming_query": "search query to find supporting evidence",
      "challenging_query": "search query to find counter-evidence or alternatives"
    }}
  ]
}}

Make queries specific and likely to return useful research data. Avoid generic or biased queries."""

ANALYZE_THEMES_PROMPT = """Analyze the following research data and extract patterns and themes.

{focus_context}

Research Data:
{research_data}

User's Idea Direction (if provided):
{user_idea}

Identify:
1. Recurring themes across the data
2. Strong patterns that appear multiple times
3. Connections between different data points
4. Evidence that supports or contradicts the user's idea (if provided)

Respond with a JSON object:
{{
  "themes": {{
    "market_growth": ["facts related to market growth"],
    "user_needs": ["facts about user needs and pain points"],
    "competition": ["facts about competitive landscape"],
    "trends": ["facts about industry trends"],
    "idea_alignment": ["facts that relate to the user's idea direction"]
  }},
  "key_patterns": [
    {{
      "pattern": "description of the pattern",
      "evidence_count": 3,
      "sources": ["fact 1", "fact 2", "fact 3"]
    }}
  ],
  "idea_support_score": 0.0
}}

The idea_support_score should be between 0.0 and 1.0, indicating how well the evidence supports the user's idea (if provided). If no idea was provided, set to null."""

FORM_CONCLUSIONS_PROMPT = """Based on the analyzed themes and patterns, form hypotheses about the market opportunity.

{focus_context}

Analysis Themes:
{themes}

Key Patterns:
{patterns}

User's Idea Direction:
{user_idea}

Original Proposal Context:
{proposal_context}

Form 3-5 specific, testable conclusions about:
1. Market opportunity viability
2. Target user validation
3. Competitive positioning
4. Key success factors
5. Potential risks or challenges

Each conclusion should be:
- Specific and falsifiable
- Grounded in the evidence
- Relevant to the product opportunity

Respond with a JSON object:
{{
  "conclusions": [
    {{
      "conclusion_id": "conc_001",
      "statement": "specific hypothesis statement",
      "supporting_evidence": ["evidence 1", "evidence 2"],
      "confidence": "low",
      "category": "market_opportunity|user_validation|competition|success_factors|risks"
    }}
  ],
  "idea_alignment": {{
    "score": 0.0,
    "supporting_conclusions": ["conc_001"],
    "contradicting_conclusions": []
  }}
}}

Initial confidence should be "low" for all conclusions until verified."""
