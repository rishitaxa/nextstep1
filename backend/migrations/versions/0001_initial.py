"""Initial migration."""
from __future__ = annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")

    # users table
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("email", sa.CITEXT, nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("email_verified", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_users_email_verified", "users", ["email_verified"])

    # profiles table
    op.create_table(
        "profiles",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("desired_roles", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("skills", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("graduation_year", sa.Integer, nullable=True),
        sa.Column("years_experience", sa.Integer, nullable=True),
        sa.Column("employment_types", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("preferred_locations", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("remote_ok", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("notify_email", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("notify_frequency", sa.String(20), nullable=False, server_default="daily"),
        sa.Column("timezone", sa.String(50), nullable=False, server_default="UTC"),
        sa.Column("min_match_score", sa.Integer, nullable=False, server_default="60"),
        sa.Column("resume_text", sa.Text, nullable=True),
        sa.Column("profile_embedding", sa.ARRAY(sa.Float), nullable=True),  # Will be vector(1536)
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_profiles_graduation_year", "profiles", ["graduation_year"])
    op.create_index("ix_profiles_notify_frequency", "profiles", ["notify_frequency"])

    # skills table
    op.create_table(
        "skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("aliases", postgresql.ARRAY(sa.String(100)), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.execute("CREATE INDEX ix_skills_name_trgm ON skills USING gin (name gin_trgm_ops)")

    # sources table
    op.create_table(
        "sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("connector_class", sa.String(100), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=True),
        sa.Column("config", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("legal_basis", sa.String(50), nullable=False),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_status", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_sources_enabled", "sources", ["enabled"])
    op.create_index("ix_sources_connector_class", "sources", ["connector_class"])

    # jobs table
    op.create_table(
        "jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=False),
        sa.Column("canonical_hash", sa.String(64), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("title_normalized", sa.String(500), nullable=False),
        sa.Column("company", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("remote_type", sa.String(20), nullable=False, server_default="onsite"),
        sa.Column("employment_type", sa.String(20), nullable=False, server_default="full_time"),
        sa.Column("seniority", sa.String(20), nullable=True),
        sa.Column("min_years", sa.Integer, nullable=True),
        sa.Column("max_years", sa.Integer, nullable=True),
        sa.Column("grad_year_min", sa.Integer, nullable=True),
        sa.Column("grad_year_max", sa.Integer, nullable=True),
        sa.Column("required_skills", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("preferred_skills", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("salary_min", sa.Integer, nullable=True),
        sa.Column("salary_max", sa.Integer, nullable=True),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("apply_url", sa.Text, nullable=False),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("raw", postgresql.JSONB, nullable=False, server_default="{}"),
        # embedding will be added as vector(1536) after vector extension is created
        sa.Column("search_tsv", sa.Text, nullable=True),
    )
    op.create_unique_constraint("uq_jobs_source_external", "jobs", ["source_id", "external_id"])
    op.create_index("ix_jobs_source_id", "jobs", ["source_id"])
    op.create_index("ix_jobs_canonical_hash", "jobs", ["canonical_hash"])
    op.create_index("ix_jobs_title_normalized", "jobs", ["title_normalized"])
    op.create_index("ix_jobs_company", "jobs", ["company"])
    op.create_index("ix_jobs_city", "jobs", ["city"])
    op.create_index("ix_jobs_country", "jobs", ["country"])
    op.create_index("ix_jobs_remote_type", "jobs", ["remote_type"])
    op.create_index("ix_jobs_employment_type", "jobs", ["employment_type"])
    op.create_index("ix_jobs_seniority", "jobs", ["seniority"])
    op.create_index("ix_jobs_posted_at", "jobs", ["posted_at"])
    op.create_index("ix_jobs_first_seen_at", "jobs", ["first_seen_at"])
    op.create_index("ix_jobs_is_active", "jobs", ["is_active"])
    op.execute("CREATE INDEX ix_jobs_required_skills ON jobs USING gin (required_skills)")
    op.execute("CREATE INDEX ix_jobs_preferred_skills ON jobs USING gin (preferred_skills)")
    # Partial unique index for canonical_hash on active jobs
    op.execute("CREATE UNIQUE INDEX uq_jobs_canonical_hash_active ON jobs (canonical_hash) WHERE is_active = true")

    # matches table
    op.create_table(
        "matches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.Integer, nullable=False),
        sa.Column("breakdown", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("reason", sa.Text, nullable=True),
        sa.Column("missing_skills", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_unique_constraint("uq_matches_user_job", "matches", ["user_id", "job_id"])
    op.create_index("ix_matches_user_id", "matches", ["user_id"])
    op.create_index("ix_matches_job_id", "matches", ["job_id"])
    op.create_index("ix_matches_score", "matches", ["score"])
    op.create_index("ix_matches_user_score", "matches", ["user_id", "score"])

    # feedback table
    op.create_table(
        "feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_feedback_user_id", "feedback", ["user_id"])
    op.create_index("ix_feedback_job_id", "feedback", ["job_id"])
    op.create_index("ix_feedback_user_action", "feedback", ["user_id", "action"])
    op.create_index("ix_feedback_job_action", "feedback", ["job_id", "action"])

    # notifications table
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_unique_constraint("uq_notifications_user_job_channel", "notifications", ["user_id", "job_id", "channel"])
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_job_id", "notifications", ["job_id"])
    op.create_index("ix_notifications_status", "notifications", ["status"])
    op.create_index("ix_notifications_user_status", "notifications", ["user_id", "status"])

    # ingestion_runs table
    op.create_table(
        "ingestion_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("found", sa.Integer, nullable=False, server_default="0"),
        sa.Column("new", sa.Integer, nullable=False, server_default="0"),
        sa.Column("updated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("errors", sa.Integer, nullable=False, server_default="0"),
        sa.Column("llm_cost", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="running"),
        sa.Column("error_message", sa.Text, nullable=True),
    )
    op.create_index("ix_ingestion_runs_source_started", "ingestion_runs", ["source_id", "started_at"])
    op.create_index("ix_ingestion_runs_status", "ingestion_runs", ["status"])

    # Add embedding columns as vector(1536) (requires pgvector extension)
    op.execute("ALTER TABLE profiles ADD COLUMN profile_embedding vector(1536)")
    op.execute("ALTER TABLE jobs ADD COLUMN embedding vector(1536)")

    # Create HNSW indexes for vector similarity search
    op.execute("CREATE INDEX ix_profiles_profile_embedding_hnsw ON profiles USING hnsw (profile_embedding vector_cosine_ops)")
    op.execute("CREATE INDEX ix_jobs_embedding_hnsw ON jobs USING hnsw (embedding vector_cosine_ops)")

    # Create GIN index for full-text search on search_tsv column
    op.execute("CREATE INDEX ix_jobs_search_tsv_gin ON jobs USING gin (search_tsv)")
    # Create trigger to update search_tsv automatically
    op.execute("""
        CREATE OR REPLACE FUNCTION update_job_search_tsv()
        RETURNS trigger AS $$
        BEGIN
            NEW.search_tsv := to_tsvector('english', coalesce(NEW.title, '') || ' ' || coalesce(NEW.description, ''));
            RETURN NEW;
        END
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trigger_update_job_search_tsv
        BEFORE INSERT OR UPDATE ON jobs
        FOR EACH ROW EXECUTE FUNCTION update_job_search_tsv();
    """)


def downgrade() -> None:
    op.drop_table("ingestion_runs")
    op.drop_table("notifications")
    op.drop_table("feedback")
    op.drop_table("matches")
    op.drop_table("jobs")
    op.drop_table("sources")
    op.drop_table("skills")
    op.drop_table("profiles")
    op.drop_table("users")

    op.execute("DROP EXTENSION IF EXISTS vector")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
    op.execute("DROP EXTENSION IF EXISTS citext")
    op.execute("DROP EXTENSION IF EXISTS \"uuid-ossp\"")