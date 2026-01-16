"""Unit tests for database operations."""

import json
import pytest
import tempfile
from datetime import datetime
from pathlib import Path

from src.storage.database import Database
from src.storage.models import (
    AnalysisCache,
    AnalysisRun,
    AnalysisStage,
    ContentType,
    NormalizedContent,
    RawPost,
    RunStatus,
    Source,
)


@pytest.fixture
def db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    database = Database(db_path)
    database.init_db()
    yield database
    database.close()
    Path(db_path).unlink(missing_ok=True)


class TestDatabaseInit:
    """Test database initialization."""

    def test_init_creates_tables(self, db):
        # Check tables exist
        tables = db.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = [t[0] for t in tables]

        assert "raw_posts" in table_names
        assert "normalized_content" in table_names
        assert "analysis_cache" in table_names
        assert "analysis_runs" in table_names

    def test_default_path(self):
        # Just verify it doesn't crash with default path
        db = Database()
        assert db.db_path.name == "data.db"


class TestRawPostOperations:
    """Test raw post CRUD operations."""

    def test_upsert_raw_post(self, db):
        post = RawPost(
            source=Source.REDDIT,
            external_id="test123",
            data={"title": "Test Post", "score": 50},
        )

        post_id = db.upsert_raw_post(post)
        assert post_id > 0

    def test_upsert_deduplicates(self, db):
        post = RawPost(
            source=Source.REDDIT,
            external_id="duplicate_test",
            data={"version": 1},
        )

        id1 = db.upsert_raw_post(post)
        id2 = db.upsert_raw_post(post)

        assert id1 == id2

    def test_get_raw_posts(self, db):
        # Insert multiple posts
        for i in range(3):
            db.upsert_raw_post(
                RawPost(
                    source=Source.REDDIT,
                    external_id=f"post_{i}",
                    data={"index": i},
                )
            )

        posts = db.get_raw_posts(source=Source.REDDIT)
        assert len(posts) == 3

    def test_get_raw_post_count(self, db):
        # Insert reddit posts
        db.upsert_raw_post(
            RawPost(source=Source.REDDIT, external_id="count_test_reddit_1", data={})
        )
        db.upsert_raw_post(
            RawPost(source=Source.REDDIT, external_id="count_test_reddit_2", data={})
        )
        # Insert hackernews post
        db.upsert_raw_post(
            RawPost(source=Source.HACKERNEWS, external_id="count_test_hn_1", data={})
        )

        assert db.get_raw_post_count(Source.REDDIT) == 2
        assert db.get_raw_post_count(Source.HACKERNEWS) == 1

    def test_raw_post_exists(self, db):
        db.upsert_raw_post(
            RawPost(
                source=Source.PRODUCTHUNT,
                external_id="exists_test",
                data={},
            )
        )

        assert db.raw_post_exists(Source.PRODUCTHUNT, "exists_test")
        assert not db.raw_post_exists(Source.PRODUCTHUNT, "nonexistent")
        assert not db.raw_post_exists(Source.REDDIT, "exists_test")


class TestNormalizedContentOperations:
    """Test normalized content operations."""

    def test_insert_normalized_content(self, db):
        # First insert a raw post
        raw_id = db.upsert_raw_post(
            RawPost(
                source=Source.REDDIT,
                external_id="raw_for_norm",
                data={},
            )
        )

        content = NormalizedContent(
            raw_post_id=raw_id,
            content_type=ContentType.FEATURE_REQUEST,
            title="Need X feature",
            body="Please add X feature because...",
            engagement_score=80,
            source=Source.REDDIT,
            external_url="https://reddit.com/r/test",
        )

        content_id = db.insert_normalized_content(content)
        assert content_id > 0

    def test_get_normalized_content_with_filters(self, db):
        # Insert test data
        raw_id = db.upsert_raw_post(
            RawPost(source=Source.REDDIT, external_id="raw1", data={})
        )

        db.insert_normalized_content(
            NormalizedContent(
                raw_post_id=raw_id,
                content_type=ContentType.COMPLAINT,
                source=Source.REDDIT,
                engagement_score=90,
            )
        )
        db.insert_normalized_content(
            NormalizedContent(
                raw_post_id=raw_id,
                content_type=ContentType.FEATURE_REQUEST,
                source=Source.REDDIT,
                engagement_score=30,
            )
        )

        # Filter by type
        complaints = db.get_normalized_content(content_type=ContentType.COMPLAINT)
        assert len(complaints) == 1

        # Filter by engagement
        high_engagement = db.get_normalized_content(min_engagement=50)
        assert len(high_engagement) == 1
        assert high_engagement[0].engagement_score == 90


class TestAnalysisCacheOperations:
    """Test analysis cache operations."""

    def test_store_and_retrieve_cache(self, db):
        # Valid 64-character SHA-256 hash
        test_hash = "a" * 64
        cache = AnalysisCache(
            stage=AnalysisStage.SUMMARIZE,
            input_hash=test_hash,
            output={"themes": ["AI", "ML"], "count": 10},
            model_used="claude-sonnet-4-20250514",
            tokens_used=500,
        )

        db.store_cached_analysis(cache)

        retrieved = db.get_cached_analysis(AnalysisStage.SUMMARIZE, test_hash)
        assert retrieved is not None
        assert retrieved.output["themes"] == ["AI", "ML"]
        assert retrieved.tokens_used == 500

    def test_cache_miss(self, db):
        # Valid hash that doesn't exist
        nonexistent_hash = "b" * 64
        result = db.get_cached_analysis(AnalysisStage.VALIDATE, nonexistent_hash)
        assert result is None

    def test_clear_cache_all(self, db):
        # Add some cache entries with valid hashes
        hash1 = "1" * 64
        hash2 = "2" * 64
        db.store_cached_analysis(
            AnalysisCache(stage=AnalysisStage.SUMMARIZE, input_hash=hash1, output={})
        )
        db.store_cached_analysis(
            AnalysisCache(stage=AnalysisStage.VALIDATE, input_hash=hash2, output={})
        )

        deleted = db.clear_cache()
        assert deleted == 2

    def test_clear_cache_by_stage(self, db):
        sum_hash = "s" * 64
        gaps_hash = "g" * 64

        db.store_cached_analysis(
            AnalysisCache(stage=AnalysisStage.SUMMARIZE, input_hash=sum_hash, output={})
        )
        db.store_cached_analysis(
            AnalysisCache(stage=AnalysisStage.GAPS, input_hash=gaps_hash, output={})
        )

        deleted = db.clear_cache(AnalysisStage.SUMMARIZE)
        assert deleted == 1

        # Gaps cache should still exist
        assert db.get_cached_analysis(AnalysisStage.GAPS, gaps_hash) is not None

    def test_get_cache_stats(self, db):
        stat_hash = "c" * 64
        db.store_cached_analysis(
            AnalysisCache(
                stage=AnalysisStage.SUMMARIZE,
                input_hash=stat_hash,
                output={"data": "x" * 100},
            )
        )

        stats = db.get_cache_stats()
        assert "summarize" in stats
        assert stats["summarize"]["count"] == 1
        assert stats["summarize"]["size"] > 0


class TestAnalysisRunOperations:
    """Test analysis run operations."""

    def test_create_analysis_run(self, db):
        run = AnalysisRun(
            run_id="test_run_001",
            date_range_start=datetime(2024, 1, 1),
            date_range_end=datetime(2024, 1, 31),
            sources_used=[Source.REDDIT, Source.HACKERNEWS],
            status=RunStatus.IN_PROGRESS,
        )

        run_id = db.create_analysis_run(run)
        assert run_id > 0

    def test_get_analysis_run(self, db):
        run = AnalysisRun(
            run_id="get_test_run",
            sources_used=[Source.PRODUCTHUNT],
            status=RunStatus.COMPLETED,
            final_output_path="/reports/test.md",
        )
        db.create_analysis_run(run)

        retrieved = db.get_analysis_run("get_test_run")
        assert retrieved is not None
        assert retrieved.status == RunStatus.COMPLETED
        assert retrieved.final_output_path == "/reports/test.md"
        assert Source.PRODUCTHUNT in retrieved.sources_used

    def test_update_analysis_run(self, db):
        run = AnalysisRun(
            run_id="update_test_run",
            sources_used=[Source.TWITTER],
            status=RunStatus.IN_PROGRESS,
        )
        db.create_analysis_run(run)

        # Update status
        db.update_analysis_run(
            "update_test_run",
            status=RunStatus.COMPLETED,
            final_output_path="/output/report.md",
            completed_at=datetime.utcnow(),
        )

        updated = db.get_analysis_run("update_test_run")
        assert updated.status == RunStatus.COMPLETED
        assert updated.final_output_path == "/output/report.md"
        assert updated.completed_at is not None

    def test_get_recent_runs(self, db):
        for i in range(5):
            db.create_analysis_run(
                AnalysisRun(
                    run_id=f"recent_run_{i}",
                    sources_used=[Source.REDDIT],
                    status=RunStatus.COMPLETED,
                )
            )

        recent = db.get_recent_runs(limit=3)
        assert len(recent) == 3


class TestUtilityMethods:
    """Test utility methods."""

    def test_compute_hash(self):
        hash1 = Database.compute_hash({"a": 1, "b": 2})
        hash2 = Database.compute_hash({"b": 2, "a": 1})  # Same data, different order
        hash3 = Database.compute_hash({"a": 1, "b": 3})  # Different data

        # Same data should produce same hash (with sort_keys=True)
        assert hash1 == hash2
        # Different data should produce different hash
        assert hash1 != hash3

    def test_get_database_size(self, db):
        # Add some data
        db.upsert_raw_post(
            RawPost(
                source=Source.REDDIT,
                external_id="size_test",
                data={"large": "x" * 1000},
            )
        )

        size = db.get_database_size()
        assert size > 0

    def test_get_last_scrape_date(self, db):
        db.upsert_raw_post(
            RawPost(
                source=Source.HACKERNEWS,
                external_id="date_test",
                data={},
            )
        )

        last_date = db.get_last_scrape_date(Source.HACKERNEWS)
        assert last_date is not None
        assert isinstance(last_date, datetime)

        # No data for this source
        no_date = db.get_last_scrape_date(Source.TWITTER)
        assert no_date is None
