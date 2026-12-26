"""Module A3: Manufacturability Assessment Assistant & 10-Concept Benchmark Runner."""

from __future__ import annotations

import json
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config_loader import (
    load_benchmark_concepts,
    load_craft_rules,
    load_equipment_capabilities,
)
from app.craft_engine import evaluate_manufacturability
from app.database import get_db
from app.models import ManufacturabilityAssessment, utcnow

router = APIRouter(prefix="/api/v1/manufacturability", tags=["Manufacturability Assessment"])


class AssessRequest(BaseModel):
    concept_name: str = Field(..., min_length=2)
    industry_cluster: str = Field(..., description="gold_jewelry or hardwood_furniture")
    studio_id: str | None = None
    concept_id: int | None = None
    specs: dict[str, Any] = Field(..., description="Physical craft parameters for YAML evaluation")


class ArtisanReviewRequest(BaseModel):
    reviewer_alias: str = Field(..., min_length=2)
    decision: Literal["confirm", "override"] = "confirm"
    artisan_verdict: Literal["manufacturable", "needs_revision", "not_manufacturable"] | None = None
    notes: str = Field(default="", description="Master artisan review rationale")


def _serialize_assessment(row: ManufacturabilityAssessment) -> dict[str, Any]:
    return {
        "id": row.id,
        "concept_id": row.concept_id,
        "concept_name": row.concept_name,
        "industry_cluster": row.industry_cluster,
        "studio_id": row.studio_id,
        "specs": json.loads(row.input_specs_json or "{}"),
        "verdict": row.verdict,
        "effective_verdict": row.artisan_verdict or row.verdict,
        "review_stage": row.review_stage,
        "violations": json.loads(row.violations_json or "[]"),
        "modifications": json.loads(row.modifications_json or "[]"),
        "equipment_checks": json.loads(row.equipment_checks_json or "[]"),
        "artisan_reviewer": row.artisan_reviewer,
        "artisan_verdict": row.artisan_verdict,
        "artisan_notes": row.artisan_notes,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "disclaimer": (
            "Two-Tier Review Notice: AI preliminary verdicts require qualified artisan "
            "confirmation prior to production tooling."
        ),
    }


@router.get("/rules")
def get_craft_rules() -> dict[str, Any]:
    """Return all human-editable YAML craft rules and workshop equipment capability profiles."""
    return {
        "craft_rules": load_craft_rules(),
        "equipment_capabilities": load_equipment_capabilities(),
    }


@router.post("/assess")
def assess_concept(payload: AssessRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Run deterministic YAML craft rules & studio equipment checks, storing AI preliminary verdict."""
    try:
        result = evaluate_manufacturability(
            industry_cluster=payload.industry_cluster,
            specs=payload.specs,
            studio_id=payload.studio_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    record = ManufacturabilityAssessment(
        concept_id=payload.concept_id,
        concept_name=payload.concept_name,
        industry_cluster=payload.industry_cluster,
        studio_id=result["studio_id"],
        input_specs_json=json.dumps(payload.specs),
        verdict=result["verdict"],
        review_stage="ai_preliminary",
        violations_json=json.dumps(result["violations"]),
        modifications_json=json.dumps(result["modifications"]),
        equipment_checks_json=json.dumps(result["equipment_checks"]),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    out = _serialize_assessment(record)
    out["summary"] = result["summary"]
    out["studio_name"] = result["studio_name"]
    return out


@router.get("/assessments")
def list_assessments(
    industry_cluster: str | None = Query(default=None),
    verdict: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(ManufacturabilityAssessment).order_by(ManufacturabilityAssessment.id.desc())
    if industry_cluster:
        stmt = stmt.where(ManufacturabilityAssessment.industry_cluster == industry_cluster)
    if verdict:
        stmt = stmt.where(ManufacturabilityAssessment.verdict == verdict)
    rows = list(db.scalars(stmt))
    return {"total": len(rows), "items": [_serialize_assessment(r) for r in rows]}


@router.get("/assessments/{assessment_id}")
def get_assessment(assessment_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(ManufacturabilityAssessment, assessment_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Assessment {assessment_id} not found.")
    return _serialize_assessment(row)


@router.post("/assessments/{assessment_id}/artisan-review")
def artisan_review(
    assessment_id: int,
    payload: ArtisanReviewRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Two-tier human artisan confirmation or override of an AI preliminary assessment."""
    row = db.get(ManufacturabilityAssessment, assessment_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Assessment {assessment_id} not found.")

    if payload.decision == "override":
        if payload.artisan_verdict is None:
            raise HTTPException(
                status_code=422,
                detail="Field 'artisan_verdict' is required when decision is 'override'.",
            )
        row.review_stage = "artisan_overridden"
        row.artisan_verdict = payload.artisan_verdict
    else:
        row.review_stage = "artisan_confirmed"
        row.artisan_verdict = payload.artisan_verdict or row.verdict

    row.artisan_reviewer = payload.reviewer_alias
    row.artisan_notes = payload.notes
    row.reviewed_at = utcnow()
    db.commit()
    db.refresh(row)
    return _serialize_assessment(row)


def _execute_benchmark() -> dict[str, Any]:
    benchmark = load_benchmark_concepts()
    concepts = benchmark.get("concepts", [])
    results: list[dict[str, Any]] = []
    exact_matches = 0
    counterexamples_total = 0
    counterexamples_detected = 0

    for item in concepts:
        evaluation = evaluate_manufacturability(
            industry_cluster=item["industry_cluster"],
            specs=item["specs"],
            studio_id=item.get("studio_id"),
        )
        actual_rules = sorted({v["rule_id"] for v in evaluation["violations"]})
        expected_rules = sorted(item.get("expected_violated_rules", []))
        verdict_match = evaluation["verdict"] == item["expected_verdict"]
        rules_match = actual_rules == expected_rules
        aligned = verdict_match and rules_match

        if aligned:
            exact_matches += 1
        if item.get("is_counterexample"):
            counterexamples_total += 1
            if evaluation["verdict"] == "not_manufacturable":
                counterexamples_detected += 1

        results.append(
            {
                "concept_id": item["concept_id"],
                "name": item["name"],
                "industry_cluster": item["industry_cluster"],
                "studio_id": evaluation["studio_id"],
                "is_counterexample": bool(item.get("is_counterexample", False)),
                "expected_verdict": item["expected_verdict"],
                "actual_verdict": evaluation["verdict"],
                "expected_violated_rules": expected_rules,
                "actual_violated_rules": actual_rules,
                "aligned": aligned,
                "violations": evaluation["violations"],
                "modifications": evaluation["modifications"],
                "artisan_rationale": item.get("artisan_rationale", ""),
            }
        )

    total = len(concepts)
    return {
        "benchmark_version": benchmark.get("benchmark_version", "1.0"),
        "total": total,
        "matched": exact_matches,
        "alignment_rate": round(exact_matches / total, 4) if total else 0.0,
        "counterexamples_total": counterexamples_total,
        "counterexamples_detected": counterexamples_detected,
        "results": results,
    }


@router.post("/benchmark")
def run_benchmark_post() -> dict[str, Any]:
    """Run all 10 benchmark concepts through the live YAML craft-rule engine."""
    return _execute_benchmark()


@router.get("/benchmark")
def run_benchmark_get() -> dict[str, Any]:
    """GET convenience alias to run the 10-concept manufacturability benchmark."""
    return _execute_benchmark()
