"""SQLAlchemy ORM models for the Craft AI Co-Creation & C2M Platform."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CulturalPattern(Base):
    __tablename__ = "cultural_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    name_zh: Mapped[str] = mapped_column(String(160), default="")
    industry_cluster: Mapped[str] = mapped_column(String(64), index=True)
    motif_tags_json: Mapped[str] = mapped_column(Text, default="[]")
    colors_json: Mapped[str] = mapped_column(Text, default="[]")
    style_description: Mapped[str] = mapped_column(Text, default="")
    svg_preview: Mapped[str] = mapped_column(Text, default="")
    authorization_source: Mapped[str] = mapped_column(String(80), nullable=False)
    usage_scope: Mapped[str] = mapped_column(String(80), nullable=False)
    provenance_note: Mapped[str] = mapped_column(Text, default="")
    folklore_disclaimer: Mapped[str] = mapped_column(Text, default="")
    license_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DesignConcept(Base):
    __tablename__ = "design_concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    concept_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    industry_cluster: Mapped[str] = mapped_column(String(64), index=True)
    prompt: Mapped[str] = mapped_column(Text, default="")
    base_form: Mapped[str] = mapped_column(String(80), default="pendant")
    material: Mapped[str] = mapped_column(String(80), default="18k_gold")
    reference_style: Mapped[str] = mapped_column(String(120), default="coastal_heritage")
    pattern_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cultural_patterns.id"), nullable=True)
    palette_json: Mapped[str] = mapped_column(Text, default="[]")
    material_variants_json: Mapped[str] = mapped_column(Text, default="[]")
    series_expansion_json: Mapped[str] = mapped_column(Text, default="[]")
    svg_preview: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ManufacturabilityAssessment(Base):
    __tablename__ = "manufacturability_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    concept_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("design_concepts.id"), nullable=True)
    concept_name: Mapped[str] = mapped_column(String(180), nullable=False)
    industry_cluster: Mapped[str] = mapped_column(String(64), index=True)
    studio_id: Mapped[str] = mapped_column(String(80), nullable=False)
    input_specs_json: Mapped[str] = mapped_column(Text, default="{}")
    verdict: Mapped[str] = mapped_column(String(32), index=True)
    review_stage: Mapped[str] = mapped_column(String(32), default="ai_preliminary")
    violations_json: Mapped[str] = mapped_column(Text, default="[]")
    modifications_json: Mapped[str] = mapped_column(Text, default="[]")
    equipment_checks_json: Mapped[str] = mapped_column(Text, default="[]")
    artisan_reviewer: Mapped[str | None] = mapped_column(String(100), nullable=True)
    artisan_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    artisan_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    co_creation_model: Mapped[str] = mapped_column(String(40), index=True)
    concept_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("design_concepts.id"), nullable=True)
    concept_title: Mapped[str] = mapped_column(String(180), nullable=False)
    industry_cluster: Mapped[str] = mapped_column(String(64), index=True)
    buyer_alias: Mapped[str] = mapped_column(String(120), nullable=False)
    designer_alias: Mapped[str] = mapped_column(String(120), default="Atelier Designer (Synthetic)")
    factory_id: Mapped[str] = mapped_column(String(80), default="studio_gold_alpha")
    factory_name: Mapped[str] = mapped_column(String(160), default="Harbor Gold Atelier (Synthetic)")
    ip_licensor_alias: Mapped[str] = mapped_column(String(120), default="Maritime Heritage IP Pool")
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    status: Mapped[str] = mapped_column(String(32), default="ordered", index=True)
    edition_serial: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    edition_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    collector_archive_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    delivery_sla_due: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    qc_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    qc_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tracking_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    refund_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    dispute_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    dispute_resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    state_history_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    ledger_entries: Mapped[list[RevenueLedgerEntry]] = relationship(
        "RevenueLedgerEntry", back_populates="order", cascade="all, delete-orphan"
    )


class RevenueLedgerEntry(Base):
    __tablename__ = "revenue_ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id"), index=True)
    transaction_group_id: Mapped[str] = mapped_column(String(64), index=True)
    entry_type: Mapped[str] = mapped_column(String(40), index=True)
    account_role: Mapped[str] = mapped_column(String(40), index=True)
    account_alias: Mapped[str] = mapped_column(String(120), nullable=False)
    debit_cents: Mapped[int] = mapped_column(Integer, default=0)
    credit_cents: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    memo: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    order: Mapped[Order] = relationship("Order", back_populates="ledger_entries")


class WorkflowExecutionLog(Base):
    __tablename__ = "workflow_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    industry_id: Mapped[str] = mapped_column(String(64), index=True)
    workflow_id: Mapped[str] = mapped_column(String(80), index=True)
    workflow_name: Mapped[str] = mapped_column(String(160), nullable=False)
    triggered_by: Mapped[str] = mapped_column(String(120), default="ops_operator")
    input_payload_json: Mapped[str] = mapped_column(Text, default="{}")
    steps_executed_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="completed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GeneratedStorefront(Base):
    __tablename__ = "generated_storefronts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    brand_alias: Mapped[str] = mapped_column(String(160), nullable=False)
    industry_cluster: Mapped[str] = mapped_column(String(64), index=True)
    domain_slug: Mapped[str] = mapped_column(String(120), index=True)
    languages_json: Mapped[str] = mapped_column(Text, default="[]")
    pages_json: Mapped[str] = mapped_column(Text, default="{}")
    sitemap_xml: Mapped[str] = mapped_column(Text, default="")
    seo_audit_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CrmLead(Base):
    __tablename__ = "crm_leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lead_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    buyer_alias: Mapped[str] = mapped_column(String(120), nullable=False)
    company_alias: Mapped[str] = mapped_column(String(160), nullable=False)
    country: Mapped[str] = mapped_column(String(80), default="United States")
    language: Mapped[str] = mapped_column(String(16), default="en")
    industry_cluster: Mapped[str] = mapped_column(String(64), index=True)
    inquiry_text: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_order_cents: Mapped[int] = mapped_column(Integer, default=0)
    intent_score: Mapped[int] = mapped_column(Integer, default=50)
    intent_tier: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(32), default="followup_scheduled", index=True)
    assigned_agent: Mapped[str] = mapped_column(String(120), default="Global Trade Desk")
    followup_task_json: Mapped[str] = mapped_column(Text, default="{}")
    followup_history_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class IpJobRun(Base):
    __tablename__ = "ip_job_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    episode_title: Mapped[str] = mapped_column(String(180), nullable=False)
    trigger_mode: Mapped[str] = mapped_column(String(40), default="verify_and_audit")
    pipeline_stages_json: Mapped[str] = mapped_column(Text, default="[]")
    content_review_passed: Mapped[bool] = mapped_column(Boolean, default=True)
    output_artifacts_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="completed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CompetitionEntry(Base):
    __tablename__ = "competition_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    track: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    designer_alias: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(80), default="Global")
    concept_summary: Mapped[str] = mapped_column(Text, default="")
    specs_json: Mapped[str] = mapped_column(Text, default="{}")
    assessment_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("manufacturability_assessments.id"), nullable=True)
    manufacturability_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    judge_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    judge_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="submitted", index=True)
    promoted_order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("orders.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
