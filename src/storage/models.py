"""Pydantic models for all data entities."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Source(str, Enum):
    """Supported data sources."""

    PRODUCTHUNT = "producthunt"
    REDDIT = "reddit"
    TWITTER = "twitter"
    HACKERNEWS = "hackernews"
    PERPLEXITY = "perplexity"


class QueryCategory(str, Enum):
    """Perplexity query categories for research angles."""

    MARKET_TRENDS = "market_trends"
    PAIN_POINTS = "pain_points"
    COMPETITORS = "competitors"
    SOLUTIONS = "solutions"
    STATISTICS = "statistics"


class ContentType(str, Enum):
    """Content classification types."""

    PRODUCT_LAUNCH = "product_launch"
    USER_REQUEST = "user_request"
    COMPLAINT = "complaint"
    FEATURE_REQUEST = "feature_request"
    DISCUSSION = "discussion"


class AnalysisStage(str, Enum):
    """Pipeline analysis stages."""

    SUMMARIZE = "summarize"
    CROSS_REFERENCE = "cross_reference"
    VALIDATE = "validate"
    GAPS = "gaps"
    PROPOSAL = "proposal"
    REFINE = "refine"


class PipelineStage(str, Enum):
    """Enhanced refinement pipeline stages."""

    RESEARCH = "research"
    ANALYZE = "analyze"
    CONCLUDE = "conclude"
    VERIFY = "verify"
    OUTPUT = "output"


class ConfidenceLevel(str, Enum):
    """Three-tier confidence scoring for conclusions."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ProgressStatus(str, Enum):
    """Progress event status values."""

    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class RunStatus(str, Enum):
    """Analysis run status values."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DemandSignal(str, Enum):
    """Market demand signal strength."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RawPost(BaseModel):
    """Raw scraped content from a source platform."""

    id: Optional[int] = None
    source: Source
    external_id: str
    data: dict[str, Any]
    scraped_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}


class NormalizedContent(BaseModel):
    """Standardized content extracted from raw posts."""

    id: Optional[int] = None
    raw_post_id: int
    content_type: ContentType
    title: Optional[str] = None
    body: Optional[str] = None
    engagement_score: int = Field(ge=0, le=100)
    source: Source
    external_url: Optional[str] = None
    created_at: Optional[datetime] = None
    processed_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}


class AnalysisCache(BaseModel):
    """Cached AI analysis response."""

    id: Optional[int] = None
    stage: AnalysisStage
    input_hash: str = Field(min_length=64, max_length=64)
    output: dict[str, Any]
    model_used: Optional[str] = None
    tokens_used: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}


class AnalysisRun(BaseModel):
    """Execution record for analysis runs."""

    id: Optional[int] = None
    run_id: str
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    sources_used: list[Source] = Field(default_factory=list)
    final_output_path: Optional[str] = None
    status: RunStatus = RunStatus.IN_PROGRESS
    focus_description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class Conclusion(BaseModel):
    """A hypothesis formed during the Conclude stage."""

    conclusion_id: str
    statement: str
    supporting_evidence: list[str] = Field(default_factory=list)
    confidence: ConfidenceLevel = ConfidenceLevel.LOW
    verification_status: str = "pending"  # pending | verified | contradicted | unverified
    verification_queries: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)


class VerificationResult(BaseModel):
    """Result of verification search for a conclusion."""

    conclusion_id: str
    query: str
    confirming_facts: list[str] = Field(default_factory=list)
    contradicting_facts: list[str] = Field(default_factory=list)
    search_succeeded: bool = True


class PipelineState(BaseModel):
    """Intermediate state passed between pipeline stages."""

    state_id: str
    original_proposal_id: str
    user_idea: Optional[str] = None
    current_stage: PipelineStage = PipelineStage.RESEARCH
    completed_stages: list[PipelineStage] = Field(default_factory=list)

    # Accumulated data
    research_results: list["WebSearchResult"] = Field(default_factory=list)
    analysis_themes: dict[str, list[str]] = Field(default_factory=dict)
    conclusions: list[Conclusion] = Field(default_factory=list)
    verification_results: list[VerificationResult] = Field(default_factory=list)

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_quick_mode: bool = False
    skipped_stages: list[PipelineStage] = Field(default_factory=list)
    original_report_path: Optional[str] = None


class MarketGap(BaseModel):
    """Identified market opportunity (in-memory only)."""

    gap_id: str
    description: str
    demand_signal: DemandSignal
    competitive_landscape: str
    evidence: dict[str, list[str]]


class ProductProposal(BaseModel):
    """Generated product proposal (in-memory only)."""

    proposal_id: str
    gap_id: str
    problem_statement: str
    solution_approach: str
    target_audience: dict[str, str] = Field(default_factory=dict)
    hackathon_scope: str = ""
    success_criteria: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    template_content: str = ""

    # Refinement-specific fields (optional)
    original_proposal_id: Optional[str] = None
    is_refined: bool = False
    web_search_evidence: list[str] = Field(default_factory=list)

    # Enhanced refinement fields (optional)
    conclusions: Optional[list["Conclusion"]] = None
    evidence_confidence: Optional[ConfidenceLevel] = None
    idea_alignment_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class WebSearchResult(BaseModel):
    """Single web search result from Perplexity."""

    query: str
    response_text: str
    citations: list[str] = Field(default_factory=list)
    extracted_facts: list[str] = Field(default_factory=list)
    relevance_score: float = Field(ge=0.0, le=1.0, default=0.5)
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class PerplexityQuery(BaseModel):
    """Generated search query for Perplexity scraping."""

    query_text: str
    focus_context: str
    category: QueryCategory
    date_range_days: Optional[int] = None
    template_used: Optional[str] = None


class APIUsage(BaseModel):
    """Tracks API call statistics for observability."""

    id: Optional[int] = None
    api_name: str  # 'perplexity' or 'anthropic'
    call_type: Optional[str] = None  # 'search', 'chat', etc.
    tokens_used: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}


class ProgressEvent(BaseModel):
    """Progress event for real-time CLI updates."""

    source: Optional[Source] = None
    stage: str
    status: ProgressStatus
    message: str
    current: int = 0
    total: int = 0
    item_title: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class RefinementResult(BaseModel):
    """Result of a proposal refinement operation."""

    refinement_id: str
    original_proposal_id: str
    original_report_path: str
    web_search_queries: list[str] = Field(default_factory=list)
    web_search_results: list[WebSearchResult] = Field(default_factory=list)
    enhanced_evidence: dict[str, list[str]] = Field(default_factory=dict)
    refined_proposal: Optional["ProductProposal"] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    output_path: str = ""

    # Enhanced refinement fields (optional)
    pipeline_state_path: Optional[str] = None
    stages_completed: list[PipelineStage] = Field(default_factory=list)
    stages_skipped: list[PipelineStage] = Field(default_factory=list)
    was_resumed: bool = False
    conclusions: list[Conclusion] = Field(default_factory=list)


# Source-specific data schemas for type hints
class ProductHuntComment(BaseModel):
    """ProductHunt comment structure."""

    author: str
    text: str
    is_maker: bool = False
    created_at: Optional[str] = None


class ProductHuntData(BaseModel):
    """ProductHunt raw post data structure."""

    product_id: str
    name: str
    tagline: str
    description: Optional[str] = None
    url: str
    launch_date: str
    upvotes: int
    comments: list[ProductHuntComment] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)


class RedditComment(BaseModel):
    """Reddit comment structure."""

    author: str
    text: str
    score: int
    created_at: Optional[str] = None


class RedditData(BaseModel):
    """Reddit raw post data structure."""

    post_id: str
    subreddit: str
    title: str
    body: Optional[str] = None
    url: str
    score: int
    num_comments: int
    comments: list[RedditComment] = Field(default_factory=list)
    flair: Optional[str] = None
    created_at: str


class TwitterReply(BaseModel):
    """Twitter reply structure."""

    author_handle: str
    text: str
    likes: int = 0


class TwitterData(BaseModel):
    """Twitter raw post data structure."""

    tweet_id: str
    author_handle: str
    author_name: str
    text: str
    url: str
    likes: int
    retweets: int
    replies_count: int
    replies: list[TwitterReply] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    created_at: str


class HackerNewsComment(BaseModel):
    """HackerNews comment structure."""

    id: int
    author: str
    text: str
    children: list["HackerNewsComment"] = Field(default_factory=list)


class HackerNewsData(BaseModel):
    """HackerNews raw post data structure."""

    story_id: int
    type: str  # story, ask_hn, show_hn
    title: str
    url: Optional[str] = None
    text: Optional[str] = None
    author: str
    points: int
    num_comments: int
    comments: list[HackerNewsComment] = Field(default_factory=list)
    created_at: str


# Enable forward references
HackerNewsComment.model_rebuild()
