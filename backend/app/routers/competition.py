"""Module D (Bonus): Global Cultural Craft Co-Creation Competition & Module A Pre-Sale Promotion."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.craft_engine import evaluate_manufacturability
from app.database import get_db
from app.models import CompetitionEntry, ManufacturabilityAssessment
from app.order_engine import create_c2m_order

router = APIRouter(prefix="/api/v1/competition", tags=["Global Co-Creation Competition"])

COMPETITION_TRACKS = [
    {
        "track_id": "gold_jewelry",
        "title": "Track 1: Coastal Gold & Filigree Wearables",
        "prize_pool_usd": 15000,
        "manufacturability_gate": "Must pass YAML jewelry casting & hallmarking tolerances",
        "commercial_handoff": "Direct Module A artist_factory_collab limited-edition pre-sale (30% artist split)",
    },
    {
        "track_id": "hardwood_furniture",
        "title": "Track 2: Contemporary Mortise-and-Tenon Living",
        "prize_pool_usd": 20000,
        "manufacturability_gate": "Must pass YAML joinery depth, EMC, and 3-axis CNC / hand-carving checks",
        "commercial_handoff": "Direct Module A artist_factory_collab numbered heirloom run",
    },
    {
        "track_id": "cultural_ip_merch",
        "title": "Track 3: Mingwang & Qingwen Cultural IP Merchandise",
        "prize_pool_usd": 10000,
        "manufacturability_gate": "Must comply with non-exclusive folklore disclaimer & merch QC spec",
        "commercial_handoff": "Featured on multilingual independent storefront & global collector drop",
    },
]


class CompetitionEntryCreate(BaseModel):
    track: str = Field(..., description="gold_jewelry | hardwood_furniture | cultural_ip_merch")
    title: str = Field(..., min_length=3)
    designer_alias: str = Field(..., min_length=2)
    country: str = Field(default="Global")
    concept_summary: str = Field(..., min_length=5)
    specs: dict[str, Any] = Field(default_factory=dict)


class JudgeEntryRequest(BaseModel):
    judge_score: float = Field(..., ge=0.0, le=100.0)
    judge_notes: str = Field(default="")
    status: str = Field(default="shortlisted", description="shortlisted | winner | assessed")


class PromoteEntryRequest(BaseModel):
    buyer_alias: str = Field(default="Global Collector Pre-Sale Anchor (Synthetic)")
    unit_price_cents: int = Field(default=88000, gt=0)
    quantity: int = Field(default=1, ge=1)
    edition_limit: int = Field(default=50, ge=1)


def _serialize_entry(entry: CompetitionEntry) -> dict[str, Any]:
    return {
        "id": entry.id,
        "entry_code": entry.entry_code,
        "track": entry.track,
        "title": entry.title,
        "designer_alias": entry.designer_alias,
        "country": entry.country,
        "concept_summary": entry.concept_summary,
        "specs": json.loads(entry.specs_json or "{}"),
        "assessment_id": entry.assessment_id,
        "manufacturability_verdict": entry.manufacturability_verdict,
        "judge_score": entry.judge_score,
        "judge_notes": entry.judge_notes,
        "status": entry.status,
        "promoted_order_id": entry.promoted_order_id,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }


@router.get("/tracks")
def list_tracks() -> dict[str, Any]:
    return {
        "competition_name": "Global Coastal Craft & Cultural IP Co-Creation Challenge 2026",
        "tracks": COMPETITION_TRACKS,
    }


@router.get("/entries")
def list_entries(
    track: str | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(CompetitionEntry).order_by(CompetitionEntry.id.desc())
    if track:
        stmt = stmt.where(CompetitionEntry.track == track)
    if status:
        stmt = stmt.where(CompetitionEntry.status == status)
    rows = list(db.scalars(stmt))
    return {"total": len(rows), "items": [_serialize_entry(r) for r in rows]}


@router.post("/entries", status_code=201)
def submit_entry(payload: CompetitionEntryCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    valid_tracks = {t["track_id"] for t in COMPETITION_TRACKS}
    if payload.track not in valid_tracks:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid competition track '{payload.track}'. Allowed: {sorted(valid_tracks)}",
        )

    assessment_id: int | None = None
    verdict: str | None = None
    entry_status = "submitted"

    if payload.track in {"gold_jewelry", "hardwood_furniture"} and payload.specs:
        eval_res = evaluate_manufacturability(payload.track, payload.specs)
        assessment = ManufacturabilityAssessment(
            concept_name=f"[Competition] {payload.title}",
            industry_cluster=payload.track,
            studio_id=eval_res["studio_id"],
            input_specs_json=json.dumps(payload.specs),
            verdict=eval_res["verdict"],
            review_stage="ai_preliminary",
            violations_json=json.dumps(eval_res["violations"]),
            modifications_json=json.dumps(eval_res["modifications"]),
            equipment_checks_json=json.dumps(eval_res["equipment_checks"]),
        )
        db.add(assessment)
        db.flush()
        assessment_id = assessment.id
        verdict = eval_res["verdict"]
        entry_status = "assessed"

    count = db.scalar(select(func.count(CompetitionEntry.id))) or 0
    entry = CompetitionEntry(
        entry_code=f"CMP-2026-{count + 1:03d}",
        track=payload.track,
        title=payload.title,
        designer_alias=payload.designer_alias,
        country=payload.country,
        concept_summary=payload.concept_summary,
        specs_json=json.dumps(payload.specs),
        assessment_id=assessment_id,
        manufacturability_verdict=verdict,
        status=entry_status,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _serialize_entry(entry)


@router.post("/entries/{entry_id}/judge")
def judge_entry(
    entry_id: int,
    payload: JudgeEntryRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    entry = db.get(CompetitionEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"Competition entry {entry_id} not found.")
    if payload.status not in {"assessed", "shortlisted", "winner"}:
        raise HTTPException(status_code=422, detail="Judge status must be assessed, shortlisted, or winner.")

    entry.judge_score = payload.judge_score
    entry.judge_notes = payload.judge_notes
    entry.status = payload.status
    db.commit()
    db.refresh(entry)
    return _serialize_entry(entry)


@router.post("/entries/{entry_id}/promote", status_code=201)
def promote_winner_to_presale(
    entry_id: int,
    payload: PromoteEntryRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """One-click promotion of a winning/shortlisted entry into Module A artist_factory_collab pre-sale."""
    entry = db.get(CompetitionEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"Competition entry {entry_id} not found.")
    if entry.manufacturability_verdict == "not_manufacturable":
        raise HTTPException(
            status_code=409,
            detail="Cannot promote a non-manufacturable entry directly to C2M pre-sale.",
        )

    industry_cluster = entry.track if entry.track in {"gold_jewelry", "hardwood_furniture"} else "gold_jewelry"
    order = create_c2m_order(
        db,
        co_creation_model="artist_factory_collab",
        concept_title=f"[Award Edition] {entry.title}",
        industry_cluster=industry_cluster,
        buyer_alias=payload.buyer_alias,
        designer_alias=entry.designer_alias,
        unit_price_cents=payload.unit_price_cents,
        quantity=payload.quantity,
        edition_limit=payload.edition_limit,
    )
    entry.status = "promoted_to_presale"
    entry.promoted_order_id = order.id
    db.commit()
    db.refresh(entry)
    db.refresh(order)

    return {
        "entry": _serialize_entry(entry),
        "promoted_order": {
            "order_id": order.id,
            "order_number": order.order_number,
            "co_creation_model": order.co_creation_model,
            "edition_serial": order.edition_serial,
            "edition_limit": order.edition_limit,
            "collector_archive_hash": order.collector_archive_hash,
            "total_cents": order.total_cents,
            "status": order.status,
        },
    }
