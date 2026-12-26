"""Module A1: AI Creative Workstation endpoints (concept generation, style transfer, series expansion)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CulturalPattern, DesignConcept
from app.svg_studio import DEFAULT_PALETTES, generate_concept_svg, pick_palette

router = APIRouter(prefix="/api/v1/workstation", tags=["AI Creative Workstation"])


class GenerateConceptRequest(BaseModel):
    prompt: str = Field(..., min_length=3, description="Design brief or motif prompt")
    industry_cluster: str = Field(default="gold_jewelry")
    title: str | None = None
    base_form: str | None = None
    material: str | None = None
    reference_image_hint: str | None = None
    pattern_id: int | None = None
    palette: list[str] | None = None


class StyleTransferRequest(BaseModel):
    pattern_id: int = Field(..., description="Verified cultural pattern ID from Pattern Resource Library")
    base_form: str = Field(default="pendant", description="Target physical form (pendant, ring, bangle, tea_table, chair, cabinet, sneaker)")
    industry_cluster: str | None = None
    material: str | None = None
    title: str | None = None
    intensity: float = Field(default=0.8, ge=0.1, le=1.0)


def _default_form_and_material(industry_cluster: str) -> tuple[str, str]:
    if industry_cluster == "hardwood_furniture":
        return ("tea_table", "seasoned_rosewood")
    if industry_cluster == "footwear_apparel":
        return ("sneaker", "recycled_jacquard_knit")
    return ("pendant", "18k_gold")


def _build_material_variants(industry_cluster: str, primary_material: str) -> list[dict[str, Any]]:
    if industry_cluster == "hardwood_furniture":
        return [
            {"material": primary_material, "finish": "natural_raw_lacquer", "palette": ["#6E3219", "#3B1A0D", "#C79A5B"], "est_lead_days": 21},
            {"material": "burmese_padauk", "finish": "tung_oil_wax", "palette": ["#8C3B1F", "#471C0E", "#D6A868"], "est_lead_days": 18},
            {"material": "black_walnut", "finish": "shellac_barrier", "palette": ["#4A3528", "#261B14", "#C19A6B"], "est_lead_days": 16},
        ]
    if industry_cluster == "footwear_apparel":
        return [
            {"material": primary_material, "finish": "4_yarn_jacquard", "palette": ["#1B5E63", "#D95D39", "#F3EDE2"], "est_lead_days": 3},
            {"material": "organic_canvas", "finish": "satin_embroidery", "palette": ["#243B53", "#C89B3C", "#F7F3E9"], "est_lead_days": 4},
            {"material": "merino_knit", "finish": "water_repellent_coat", "palette": ["#2E4057", "#8B2635", "#ECE5D8"], "est_lead_days": 5},
        ]
    return [
        {"material": primary_material, "finish": "satin_brushed", "palette": ["#D4AF37", "#8B6914", "#1B3B4B"], "est_weight_g": 6.8},
        {"material": "24k_gold", "finish": "ancient_hammered_matte", "palette": ["#E6BE42", "#9A7209", "#7C2D12"], "est_weight_g": 8.6},
        {"material": "925_silver", "finish": "oxidized_relief", "palette": ["#C0C5CE", "#4F5B66", "#1B3B4B"], "est_weight_g": 5.1},
    ]


def _build_series_expansion(industry_cluster: str, base_form: str, title: str) -> list[dict[str, Any]]:
    stem = title.split()[0] if title else "Heritage"
    if industry_cluster == "hardwood_furniture":
        forms = [("tea_table", "Tea Table"), ("chair", "Scholar Chair"), ("cabinet", "Lattice Cabinet"), ("console", "Entry Console")]
    elif industry_cluster == "footwear_apparel":
        forms = [("sneaker", "Jacquard Sneaker"), ("scarf", "Woven Silk Scarf"), ("jacket", "Embroidered Overshirt"), ("tote", "Heritage Canvas Tote")]
    else:
        forms = [("pendant", "Filigree Pendant"), ("ring", "Relief Signet Ring"), ("bangle", "Carved Open Cuff"), ("earrings", "Wave Drop Earrings")]

    expansion = []
    for f_key, f_label in forms:
        if f_key != base_form:
            expansion.append(
                {
                    "series_title": f"{stem} Co-Creation {f_label}",
                    "base_form": f_key,
                    "compatibility": "shared_motif_and_palette",
                }
            )
    return expansion[:3]


def _serialize_concept(concept: DesignConcept, pattern: CulturalPattern | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": concept.id,
        "concept_code": concept.concept_code,
        "title": concept.title,
        "industry_cluster": concept.industry_cluster,
        "prompt": concept.prompt,
        "base_form": concept.base_form,
        "material": concept.material,
        "reference_style": concept.reference_style,
        "pattern_id": concept.pattern_id,
        "palette": json.loads(concept.palette_json or "[]"),
        "material_variants": json.loads(concept.material_variants_json or "[]"),
        "series_expansion": json.loads(concept.series_expansion_json or "[]"),
        "svg_preview": concept.svg_preview,
        "created_at": concept.created_at.isoformat() if concept.created_at else None,
    }
    if pattern is not None:
        out["applied_pattern"] = {
            "id": pattern.id,
            "code": pattern.code,
            "name": pattern.name,
            "authorization_source": pattern.authorization_source,
            "usage_scope": pattern.usage_scope,
            "folklore_disclaimer": pattern.folklore_disclaimer,
        }
    return out


def _next_concept_code(db: Session) -> str:
    count = db.scalar(select(func.count(DesignConcept.id))) or 0
    return f"CON-2026-{count + 1:03d}"


@router.post("/generate", status_code=201)
def generate_concept(payload: GenerateConceptRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Generate a deterministic SVG concept preview, material/palette variants, and series expansion."""
    default_form, default_material = _default_form_and_material(payload.industry_cluster)
    base_form = payload.base_form or default_form
    material = payload.material or default_material

    pattern: CulturalPattern | None = None
    palette = payload.palette
    if payload.pattern_id is not None:
        pattern = db.get(CulturalPattern, payload.pattern_id)
        if pattern is None:
            raise HTTPException(status_code=404, detail=f"Cultural pattern {payload.pattern_id} not found.")
        if not palette:
            palette = json.loads(pattern.colors_json or "[]")

    resolved_palette = pick_palette(payload.industry_cluster, palette or DEFAULT_PALETTES.get(payload.industry_cluster))
    title = payload.title or f"{payload.prompt[:42].strip().title()}"
    variants = _build_material_variants(payload.industry_cluster, material)
    series = _build_series_expansion(payload.industry_cluster, base_form, title)
    svg = generate_concept_svg(
        title=title,
        industry_cluster=payload.industry_cluster,
        base_form=base_form,
        material=material,
        palette=resolved_palette,
        pattern_name=pattern.name if pattern else payload.reference_image_hint,
    )

    concept = DesignConcept(
        concept_code=_next_concept_code(db),
        title=title,
        industry_cluster=payload.industry_cluster,
        prompt=payload.prompt,
        base_form=base_form,
        material=material,
        reference_style=payload.reference_image_hint or "coastal_heritage",
        pattern_id=pattern.id if pattern else None,
        palette_json=json.dumps(resolved_palette),
        material_variants_json=json.dumps(variants),
        series_expansion_json=json.dumps(series),
        svg_preview=svg,
    )
    db.add(concept)
    db.commit()
    db.refresh(concept)
    return _serialize_concept(concept, pattern)


@router.post("/style-transfer", status_code=201)
def style_transfer(payload: StyleTransferRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Apply a verified Pattern Resource Library motif onto a target product silhouette."""
    pattern = db.get(CulturalPattern, payload.pattern_id)
    if pattern is None:
        raise HTTPException(status_code=404, detail=f"Pattern {payload.pattern_id} not found.")

    cluster = payload.industry_cluster or pattern.industry_cluster
    _, default_material = _default_form_and_material(cluster)
    material = payload.material or default_material
    palette = pick_palette(cluster, json.loads(pattern.colors_json or "[]"))
    title = payload.title or f"{pattern.name} {payload.base_form.replace('_', ' ').title()}"

    svg = generate_concept_svg(
        title=title,
        industry_cluster=cluster,
        base_form=payload.base_form,
        material=material,
        palette=palette,
        pattern_name=pattern.name,
    )
    variants = _build_material_variants(cluster, material)
    series = _build_series_expansion(cluster, payload.base_form, title)

    concept = DesignConcept(
        concept_code=_next_concept_code(db),
        title=title,
        industry_cluster=cluster,
        prompt=f"Style transfer of pattern {pattern.code} ({pattern.name}) onto {payload.base_form} at intensity {payload.intensity}",
        base_form=payload.base_form,
        material=material,
        reference_style=f"pattern_transfer:{pattern.code}",
        pattern_id=pattern.id,
        palette_json=json.dumps(palette),
        material_variants_json=json.dumps(variants),
        series_expansion_json=json.dumps(series),
        svg_preview=svg,
    )
    db.add(concept)
    db.commit()
    db.refresh(concept)

    result = _serialize_concept(concept, pattern)
    result["transfer_intensity"] = payload.intensity
    return result


@router.get("/concepts")
def list_concepts(
    industry_cluster: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """List saved workstation concepts, optionally filtered by industry_cluster."""
    stmt = select(DesignConcept).order_by(DesignConcept.id.desc())
    if industry_cluster:
        stmt = stmt.where(DesignConcept.industry_cluster == industry_cluster)
    rows = list(db.scalars(stmt))
    return {"total": len(rows), "items": [_serialize_concept(r) for r in rows]}


@router.get("/concepts/{concept_id}")
def get_concept(concept_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    concept = db.get(DesignConcept, concept_id)
    if concept is None:
        raise HTTPException(status_code=404, detail=f"Concept {concept_id} not found.")
    pattern = db.get(CulturalPattern, concept.pattern_id) if concept.pattern_id else None
    return _serialize_concept(concept, pattern)
