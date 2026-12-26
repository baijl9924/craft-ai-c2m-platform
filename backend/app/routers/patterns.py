"""Module A2: Cultural Pattern Resource Library with mandatory licensing validation."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config_loader import load_licensing_policy
from app.database import get_db
from app.models import CulturalPattern
from app.svg_studio import generate_pattern_svg, pick_palette

router = APIRouter(prefix="/api/v1/patterns", tags=["Cultural Pattern Resource Library"])


class PatternCreateRequest(BaseModel):
    name: str = Field(..., min_length=2)
    name_zh: str = ""
    industry_cluster: str = Field(default="gold_jewelry")
    motif_tags: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    style_description: str = ""
    svg_preview: str | None = None
    # Kept optional in Pydantic model so missing/empty/invalid values are explicitly
    # validated against config/licensing/allowed_scopes.yaml with crystal-clear HTTP 422 errors.
    authorization_source: str | None = None
    usage_scope: str | None = None
    provenance_note: str = ""


def _serialize_pattern(p: CulturalPattern) -> dict[str, Any]:
    return {
        "id": p.id,
        "code": p.code,
        "name": p.name,
        "name_zh": p.name_zh,
        "industry_cluster": p.industry_cluster,
        "motif_tags": json.loads(p.motif_tags_json or "[]"),
        "colors": json.loads(p.colors_json or "[]"),
        "style_description": p.style_description,
        "svg_preview": p.svg_preview,
        "authorization_source": p.authorization_source,
        "usage_scope": p.usage_scope,
        "provenance_note": p.provenance_note,
        "folklore_disclaimer": p.folklore_disclaimer,
        "license_verified": p.license_verified,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _validate_licensing_fields(
    authorization_source: str | None,
    usage_scope: str | None,
) -> tuple[str, str, dict[str, Any]]:
    policy = load_licensing_policy()
    allowed_sources: dict[str, Any] = policy.get("allowed_authorization_sources", {})
    allowed_scopes: dict[str, Any] = policy.get("allowed_usage_scopes", {})
    prohibited: set[str] = set(policy.get("prohibited_sources", []))

    auth_val = (authorization_source or "").strip()
    scope_val = (usage_scope or "").strip()

    if not auth_val:
        raise HTTPException(
            status_code=422,
            detail=(
                "Mandatory licensing field 'authorization_source' is missing or empty. "
                f"Allowed values: {sorted(allowed_sources.keys())}"
            ),
        )
    if auth_val in prohibited:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Prohibited authorization_source '{auth_val}' rejected by licensing policy. "
                f"Allowed values: {sorted(allowed_sources.keys())}"
            ),
        )
    if auth_val not in allowed_sources:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Invalid authorization_source '{auth_val}'. "
                f"Must match config/licensing/allowed_scopes.yaml: {sorted(allowed_sources.keys())}"
            ),
        )

    if not scope_val:
        raise HTTPException(
            status_code=422,
            detail=(
                "Mandatory licensing field 'usage_scope' is missing or empty. "
                f"Allowed values: {sorted(allowed_scopes.keys())}"
            ),
        )
    if scope_val not in allowed_scopes:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Invalid usage_scope '{scope_val}'. "
                f"Must match config/licensing/allowed_scopes.yaml: {sorted(allowed_scopes.keys())}"
            ),
        )

    return auth_val, scope_val, policy


@router.get("/licensing-policy")
def get_licensing_policy() -> dict[str, Any]:
    """Return the active YAML licensing & usage scope validation schema."""
    return load_licensing_policy()


@router.get("")
def list_patterns(
    query: str | None = Query(default=None, description="Keyword search across name, tags, style, and provenance"),
    q: str | None = Query(default=None, description="Alias for query"),
    industry_cluster: str | None = Query(default=None),
    color: str | None = Query(default=None, description="Hex or color substring filter"),
    motif_tags: str | None = Query(default=None, description="Comma-separated motif tags"),
    usage_scope: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Multimodal pattern library search by keyword, industry_cluster, color, motif_tags, and usage_scope."""
    stmt = select(CulturalPattern).order_by(CulturalPattern.id.asc())
    if industry_cluster:
        stmt = stmt.where(CulturalPattern.industry_cluster == industry_cluster)
    if usage_scope:
        stmt = stmt.where(CulturalPattern.usage_scope == usage_scope)

    rows = list(db.scalars(stmt))
    search_term = (query or q or "").strip().lower()
    requested_tags = [t.strip().lower() for t in (motif_tags or "").split(",") if t.strip()]
    color_filter = (color or "").strip().lower()

    matched: list[dict[str, Any]] = []
    for row in rows:
        item = _serialize_pattern(row)
        tags_lower = [t.lower() for t in item["motif_tags"]]
        colors_lower = [c.lower() for c in item["colors"]]

        if search_term:
            haystack = " ".join(
                [
                    item["code"],
                    item["name"],
                    item["name_zh"],
                    item["style_description"],
                    item["provenance_note"],
                    " ".join(tags_lower),
                ]
            ).lower()
            if search_term not in haystack:
                continue

        if requested_tags and not all(any(req in t for t in tags_lower) for req in requested_tags):
            continue

        if color_filter and not any(color_filter in c for c in colors_lower):
            continue

        matched.append(item)

    return {"total": len(matched), "items": matched}


@router.post("", status_code=201)
def create_pattern(payload: PatternCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Ingest a new cultural pattern after strict authorization_source & usage_scope validation."""
    auth_val, scope_val, policy = _validate_licensing_fields(
        payload.authorization_source, payload.usage_scope
    )

    count = db.scalar(select(func.count(CulturalPattern.id))) or 0
    code = f"PAT-COAST-{count + 1:03d}"
    palette = pick_palette(payload.industry_cluster, payload.colors)
    svg = payload.svg_preview or generate_pattern_svg(
        name=payload.name,
        motif_tags=payload.motif_tags or ["heritage"],
        colors=palette,
        industry_cluster=payload.industry_cluster,
    )

    pattern = CulturalPattern(
        code=code,
        name=payload.name.strip(),
        name_zh=payload.name_zh.strip(),
        industry_cluster=payload.industry_cluster,
        motif_tags_json=json.dumps(payload.motif_tags or ["heritage"]),
        colors_json=json.dumps(palette),
        style_description=payload.style_description.strip(),
        svg_preview=svg,
        authorization_source=auth_val,
        usage_scope=scope_val,
        provenance_note=payload.provenance_note.strip() or f"Verified source: {auth_val}",
        folklore_disclaimer=policy.get("folklore_disclaimer", ""),
        license_verified=True,
    )
    db.add(pattern)
    db.commit()
    db.refresh(pattern)
    return _serialize_pattern(pattern)


@router.get("/{pattern_id}")
def get_pattern(pattern_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    pattern = db.get(CulturalPattern, pattern_id)
    if pattern is None:
        raise HTTPException(status_code=404, detail=f"Cultural pattern {pattern_id} not found.")
    return _serialize_pattern(pattern)
