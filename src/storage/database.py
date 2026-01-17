"""SQLite database operations."""

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import sqlite_utils

from .models import (
    AnalysisCache,
    AnalysisRun,
    AnalysisStage,
    ContentType,
    NormalizedContent,
    RawPost,
    RunStatus,
    Source,
)

# SQL Schema for initialization
SCHEMA = """
-- Raw scraped data
CREATE TABLE IF NOT EXISTS raw_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL CHECK(source IN ('producthunt', 'reddit', 'twitter', 'hackernews', 'perplexity')),
    external_id TEXT NOT NULL,
    data JSON NOT NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, external_id)
);

CREATE INDEX IF NOT EXISTS idx_raw_posts_source ON raw_posts(source);
CREATE INDEX IF NOT EXISTS idx_raw_posts_scraped_at ON raw_posts(scraped_at);

-- Normalized and deduplicated content
CREATE TABLE IF NOT EXISTS normalized_content (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_post_id INTEGER REFERENCES raw_posts(id),
    content_type TEXT NOT NULL CHECK(content_type IN ('product_launch', 'user_request', 'complaint', 'feature_request', 'discussion')),
    title TEXT,
    body TEXT,
    engagement_score INTEGER CHECK(engagement_score BETWEEN 0 AND 100),
    source TEXT NOT NULL,
    external_url TEXT,
    created_at TIMESTAMP,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_normalized_source ON normalized_content(source);
CREATE INDEX IF NOT EXISTS idx_normalized_type ON normalized_content(content_type);
CREATE INDEX IF NOT EXISTS idx_normalized_engagement ON normalized_content(engagement_score);

-- AI analysis cache
CREATE TABLE IF NOT EXISTS analysis_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stage TEXT NOT NULL CHECK(stage IN ('summarize', 'cross_reference', 'validate', 'gaps', 'proposal')),
    input_hash TEXT NOT NULL,
    output JSON NOT NULL,
    model_used TEXT,
    tokens_used INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(stage, input_hash)
);

CREATE INDEX IF NOT EXISTS idx_cache_stage_hash ON analysis_cache(stage, input_hash);

-- Analysis run history
CREATE TABLE IF NOT EXISTS analysis_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT UNIQUE NOT NULL,
    date_range_start DATE,
    date_range_end DATE,
    sources_used JSON,
    final_output_path TEXT,
    status TEXT DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed', 'failed', 'cancelled')),
    focus_description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_runs_status ON analysis_runs(status);
CREATE INDEX IF NOT EXISTS idx_runs_created ON analysis_runs(created_at);

-- API usage tracking for observability
CREATE TABLE IF NOT EXISTS api_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    api_name TEXT NOT NULL CHECK(api_name IN ('perplexity', 'anthropic')),
    call_type TEXT,
    tokens_used INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_api_usage_name ON api_usage(api_name);
CREATE INDEX IF NOT EXISTS idx_api_usage_created ON api_usage(created_at);
"""


class Database:
    """SQLite database wrapper for all data operations."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file. Defaults to ~/.product-ideas/data.db
        """
        if db_path is None:
            db_path = os.path.expanduser("~/.product-ideas/data.db")

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db: Optional[sqlite_utils.Database] = None

    @property
    def db(self) -> sqlite_utils.Database:
        """Lazy database connection."""
        if self._db is None:
            self._db = sqlite_utils.Database(str(self.db_path))
        return self._db

    def init_db(self) -> None:
        """Initialize database schema."""
        for statement in SCHEMA.split(";"):
            statement = statement.strip()
            if statement:
                self.db.execute(statement)
        # Run migrations for existing databases
        self._migrate_db()

    def _migrate_db(self) -> None:
        """Apply schema migrations to existing databases."""
        # Migration: Add focus_description column to analysis_runs if missing
        if "analysis_runs" in self.db.table_names():
            columns = {col.name for col in self.db["analysis_runs"].columns}
            if "focus_description" not in columns:
                self.db.execute(
                    "ALTER TABLE analysis_runs ADD COLUMN focus_description TEXT"
                )

    def close(self) -> None:
        """Close database connection."""
        if self._db is not None:
            self._db.close()
            self._db = None

    # ---- RawPost operations ----

    def upsert_raw_post(self, post: RawPost) -> int:
        """Insert or update a raw post (dedup by source+external_id).

        Returns:
            The ID of the inserted/existing row.
        """
        table = self.db["raw_posts"]

        # Check if exists
        existing = list(
            table.rows_where(
                "source = ? AND external_id = ?",
                [post.source.value, post.external_id],
            )
        )

        if existing:
            return existing[0]["id"]

        # Insert new
        table.insert(
            {
                "source": post.source.value,
                "external_id": post.external_id,
                "data": json.dumps(post.data),
                "scraped_at": post.scraped_at.isoformat(),
            }
        )
        return self.db.execute("SELECT last_insert_rowid()").fetchone()[0]

    def get_raw_posts(
        self,
        source: Optional[Source] = None,
        limit: Optional[int] = None,
    ) -> list[RawPost]:
        """Get raw posts, optionally filtered by source."""
        table = self.db["raw_posts"]

        if source:
            rows = table.rows_where("source = ?", [source.value], limit=limit)
        else:
            rows = table.rows if limit is None else list(table.rows)[:limit]

        return [
            RawPost(
                id=row["id"],
                source=Source(row["source"]),
                external_id=row["external_id"],
                data=json.loads(row["data"]) if isinstance(row["data"], str) else row["data"],
                scraped_at=datetime.fromisoformat(row["scraped_at"])
                if row["scraped_at"]
                else datetime.utcnow(),
            )
            for row in rows
        ]

    def get_raw_post_count(self, source: Optional[Source] = None) -> int:
        """Get count of raw posts."""
        if source:
            result = self.db.execute(
                "SELECT COUNT(*) FROM raw_posts WHERE source = ?",
                [source.value],
            ).fetchone()
        else:
            result = self.db.execute("SELECT COUNT(*) FROM raw_posts").fetchone()
        return result[0] if result else 0

    def raw_post_exists(self, source: Source, external_id: str) -> bool:
        """Check if a raw post already exists (for deduplication)."""
        result = self.db.execute(
            "SELECT 1 FROM raw_posts WHERE source = ? AND external_id = ? LIMIT 1",
            [source.value, external_id],
        ).fetchone()
        return result is not None

    # ---- NormalizedContent operations ----

    def insert_normalized_content(self, content: NormalizedContent) -> int:
        """Insert normalized content."""
        table = self.db["normalized_content"]
        table.insert(
            {
                "raw_post_id": content.raw_post_id,
                "content_type": content.content_type.value,
                "title": content.title,
                "body": content.body,
                "engagement_score": content.engagement_score,
                "source": content.source.value,
                "external_url": content.external_url,
                "created_at": content.created_at.isoformat() if content.created_at else None,
                "processed_at": content.processed_at.isoformat(),
            }
        )
        return self.db.execute("SELECT last_insert_rowid()").fetchone()[0]

    def get_normalized_content(
        self,
        source: Optional[Source] = None,
        content_type: Optional[ContentType] = None,
        min_engagement: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> list[NormalizedContent]:
        """Get normalized content with optional filters."""
        conditions = []
        params = []

        if source:
            conditions.append("source = ?")
            params.append(source.value)
        if content_type:
            conditions.append("content_type = ?")
            params.append(content_type.value)
        if min_engagement is not None:
            conditions.append("engagement_score >= ?")
            params.append(min_engagement)

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"SELECT * FROM normalized_content WHERE {where_clause}"
        if limit:
            query += f" LIMIT {limit}"

        rows = self.db.execute(query, params).fetchall()

        return [
            NormalizedContent(
                id=row[0],
                raw_post_id=row[1],
                content_type=ContentType(row[2]),
                title=row[3],
                body=row[4],
                engagement_score=row[5],
                source=Source(row[6]),
                external_url=row[7],
                created_at=datetime.fromisoformat(row[8]) if row[8] else None,
                processed_at=datetime.fromisoformat(row[9]) if row[9] else datetime.utcnow(),
            )
            for row in rows
        ]

    def get_normalized_content_count(self, source: Optional[Source] = None) -> int:
        """Get count of normalized content."""
        if source:
            result = self.db.execute(
                "SELECT COUNT(*) FROM normalized_content WHERE source = ?",
                [source.value],
            ).fetchone()
        else:
            result = self.db.execute("SELECT COUNT(*) FROM normalized_content").fetchone()
        return result[0] if result else 0

    # ---- AnalysisCache operations ----

    @staticmethod
    def compute_hash(data: Any) -> str:
        """Compute SHA-256 hash of input data."""
        json_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()

    def get_cached_analysis(
        self,
        stage: AnalysisStage,
        input_hash: str,
    ) -> Optional[AnalysisCache]:
        """Get cached analysis result if exists."""
        rows = list(
            self.db["analysis_cache"].rows_where(
                "stage = ? AND input_hash = ?",
                [stage.value, input_hash],
            )
        )
        if not rows:
            return None

        row = rows[0]
        return AnalysisCache(
            id=row["id"],
            stage=AnalysisStage(row["stage"]),
            input_hash=row["input_hash"],
            output=json.loads(row["output"]) if isinstance(row["output"], str) else row["output"],
            model_used=row["model_used"],
            tokens_used=row["tokens_used"],
            created_at=datetime.fromisoformat(row["created_at"])
            if row["created_at"]
            else datetime.utcnow(),
        )

    def store_cached_analysis(self, cache: AnalysisCache) -> int:
        """Store analysis result in cache."""
        table = self.db["analysis_cache"]
        table.insert(
            {
                "stage": cache.stage.value,
                "input_hash": cache.input_hash,
                "output": json.dumps(cache.output),
                "model_used": cache.model_used,
                "tokens_used": cache.tokens_used,
                "created_at": cache.created_at.isoformat(),
            },
            replace=True,
        )
        return self.db.execute("SELECT last_insert_rowid()").fetchone()[0]

    def clear_cache(self, stage: Optional[AnalysisStage] = None) -> int:
        """Clear analysis cache. Returns number of entries deleted."""
        if stage:
            result = self.db.execute(
                "DELETE FROM analysis_cache WHERE stage = ?",
                [stage.value],
            )
        else:
            result = self.db.execute("DELETE FROM analysis_cache")
        return result.rowcount

    def get_cache_stats(self) -> dict[str, dict[str, int]]:
        """Get cache statistics by stage."""
        rows = self.db.execute(
            """
            SELECT stage, COUNT(*) as count, SUM(LENGTH(output)) as size
            FROM analysis_cache
            GROUP BY stage
            """
        ).fetchall()
        return {row[0]: {"count": row[1], "size": row[2] or 0} for row in rows}

    # ---- AnalysisRun operations ----

    def create_analysis_run(self, run: AnalysisRun) -> int:
        """Create a new analysis run record."""
        table = self.db["analysis_runs"]
        table.insert(
            {
                "run_id": run.run_id,
                "date_range_start": run.date_range_start.isoformat()
                if run.date_range_start
                else None,
                "date_range_end": run.date_range_end.isoformat() if run.date_range_end else None,
                "sources_used": json.dumps([s.value for s in run.sources_used]),
                "final_output_path": run.final_output_path,
                "status": run.status.value,
                "focus_description": run.focus_description,
                "created_at": run.created_at.isoformat(),
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            }
        )
        return self.db.execute("SELECT last_insert_rowid()").fetchone()[0]

    def update_analysis_run(
        self,
        run_id: str,
        status: Optional[RunStatus] = None,
        final_output_path: Optional[str] = None,
        completed_at: Optional[datetime] = None,
    ) -> None:
        """Update an analysis run record."""
        updates = []
        params = []

        if status:
            updates.append("status = ?")
            params.append(status.value)
        if final_output_path:
            updates.append("final_output_path = ?")
            params.append(final_output_path)
        if completed_at:
            updates.append("completed_at = ?")
            params.append(completed_at.isoformat())

        if updates:
            params.append(run_id)
            self.db.execute(
                f"UPDATE analysis_runs SET {', '.join(updates)} WHERE run_id = ?",
                params,
            )

    def get_analysis_run(self, run_id: str) -> Optional[AnalysisRun]:
        """Get an analysis run by ID."""
        rows = list(self.db["analysis_runs"].rows_where("run_id = ?", [run_id]))
        if not rows:
            return None

        row = rows[0]
        sources = json.loads(row["sources_used"]) if row["sources_used"] else []
        return AnalysisRun(
            id=row["id"],
            run_id=row["run_id"],
            date_range_start=datetime.fromisoformat(row["date_range_start"])
            if row["date_range_start"]
            else None,
            date_range_end=datetime.fromisoformat(row["date_range_end"])
            if row["date_range_end"]
            else None,
            sources_used=[Source(s) for s in sources],
            final_output_path=row["final_output_path"],
            status=RunStatus(row["status"]),
            focus_description=row.get("focus_description"),
            created_at=datetime.fromisoformat(row["created_at"])
            if row["created_at"]
            else datetime.utcnow(),
            completed_at=datetime.fromisoformat(row["completed_at"])
            if row["completed_at"]
            else None,
        )

    def get_recent_runs(self, limit: int = 10) -> list[AnalysisRun]:
        """Get recent analysis runs."""
        rows = self.db.execute(
            "SELECT * FROM analysis_runs ORDER BY created_at DESC LIMIT ?",
            [limit],
        ).fetchall()

        columns = [
            "id",
            "run_id",
            "date_range_start",
            "date_range_end",
            "sources_used",
            "final_output_path",
            "status",
            "focus_description",
            "created_at",
            "completed_at",
        ]

        runs = []
        for row in rows:
            row_dict = dict(zip(columns, row))
            sources = json.loads(row_dict["sources_used"]) if row_dict["sources_used"] else []
            runs.append(
                AnalysisRun(
                    id=row_dict["id"],
                    run_id=row_dict["run_id"],
                    date_range_start=datetime.fromisoformat(row_dict["date_range_start"])
                    if row_dict["date_range_start"]
                    else None,
                    date_range_end=datetime.fromisoformat(row_dict["date_range_end"])
                    if row_dict["date_range_end"]
                    else None,
                    sources_used=[Source(s) for s in sources],
                    final_output_path=row_dict["final_output_path"],
                    status=RunStatus(row_dict["status"]),
                    focus_description=row_dict.get("focus_description"),
                    created_at=datetime.fromisoformat(row_dict["created_at"])
                    if row_dict["created_at"]
                    else datetime.utcnow(),
                    completed_at=datetime.fromisoformat(row_dict["completed_at"])
                    if row_dict["completed_at"]
                    else None,
                )
            )
        return runs

    # ---- Utility methods ----

    def get_database_size(self) -> int:
        """Get database file size in bytes."""
        if self.db_path.exists():
            return self.db_path.stat().st_size
        return 0

    def get_last_scrape_date(self, source: Optional[Source] = None) -> Optional[datetime]:
        """Get the most recent scrape date."""
        if source:
            result = self.db.execute(
                "SELECT MAX(scraped_at) FROM raw_posts WHERE source = ?",
                [source.value],
            ).fetchone()
        else:
            result = self.db.execute("SELECT MAX(scraped_at) FROM raw_posts").fetchone()

        if result and result[0]:
            return datetime.fromisoformat(result[0])
        return None

    # ---- API Usage operations ----

    def record_api_usage(
        self,
        api_name: str,
        call_type: Optional[str] = None,
        tokens_used: int = 0,
    ) -> int:
        """Record an API usage event.

        Args:
            api_name: The API name ('perplexity' or 'anthropic').
            call_type: Optional call type (e.g., 'search', 'chat').
            tokens_used: Number of tokens used (if applicable).

        Returns:
            The ID of the inserted row.
        """
        table = self.db["api_usage"]
        table.insert(
            {
                "api_name": api_name,
                "call_type": call_type,
                "tokens_used": tokens_used,
                "created_at": datetime.utcnow().isoformat(),
            }
        )
        return self.db.execute("SELECT last_insert_rowid()").fetchone()[0]

    def get_api_usage_summary(self) -> dict[str, dict[str, Any]]:
        """Get aggregated API usage statistics.

        Returns:
            Dictionary with api_name as key and stats dict as value.
            Each stats dict contains: total_calls, total_tokens.
        """
        if "api_usage" not in self.db.table_names():
            return {}

        rows = self.db.execute(
            """
            SELECT api_name, COUNT(*) as total_calls, SUM(tokens_used) as total_tokens
            FROM api_usage
            GROUP BY api_name
            """
        ).fetchall()

        return {
            row[0]: {"total_calls": row[1], "total_tokens": row[2] or 0}
            for row in rows
        }
