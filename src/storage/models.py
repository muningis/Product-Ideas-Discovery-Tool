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


class WebSearchResult(BaseModel):
    """Single web search result from Perplexity."""

    query: str
    response_text: str
    citations: list[str] = Field(default_factory=list)
    extracted_facts: list[str] = Field(default_factory=list)
    relevance_score: float = Field(ge=0.0, le=1.0, default=0.5)
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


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
