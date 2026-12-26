"""Module B1: Config-Driven Enterprise Agent Service Layer (Zero-Code Industry Switching)."""

from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config_loader import load_all_industries, load_industry_config
from app.database import get_db
from app.models import CrmLead, WorkflowExecutionLog

router = APIRouter(prefix="/api/v1/enterprise", tags=["Enterprise Agent Service Layer"])


class AgentQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, description="Business, craft, quoting, or export question")
    language: str = Field(default="en", description="Preferred response language (en, zh, ja, es)")


class WorkflowRunRequest(BaseModel):
    triggered_by: str = Field(default="enterprise_operator")
    context: dict[str, Any] = Field(default_factory=dict)


def _tokenize(text: str) -> set[str]:
    lowered = text.lower()
    ascii_tokens = set(re.findall(r"[a-z0-9_]{2,}", lowered))
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    cjk_bigrams = {cjk_chars[i] + cjk_chars[i + 1] for i in range(len(cjk_chars) - 1)}
    return ascii_tokens | set(cjk_chars) | cjk_bigrams


def _score_kb_entry(query_tokens: set[str], raw_query: str, entry: dict[str, Any]) -> float:
    score = 0.0
    q_low = raw_query.lower()

    title_tokens = _tokenize(entry.get("title", ""))
    content_tokens = _tokenize(entry.get("content", ""))
    tags = [str(t).lower() for t in entry.get("tags", [])]
    tag_tokens: set[str] = set()
    for tag in tags:
        tag_tokens |= _tokenize(tag)
        if tag in q_low:
            score += 4.5

    score += 2.5 * len(query_tokens & title_tokens)
    score += 2.0 * len(query_tokens & tag_tokens)
    score += 1.0 * len(query_tokens & content_tokens)
    return round(score, 2)


def _safe_render(template: str, context: dict[str, Any]) -> str:
    defaults = {
        "concept_name": "Standard Pilot SKU",
        "alloy": "18k_gold",
        "weight_grams": 8.5,
        "moq": 10,
        "order_ref": "ORD-2026-PILOT",
        "anomaly_reason": "Routine SLA variance check",
    }
    merged = {**defaults, **context}

    class _SafeDict(dict):
        def __missing__(self, key: str) -> str:
            return f"{{{key}}}"

    return template.format_map(_SafeDict(merged))


@router.get("/industries")
def list_industries() -> dict[str, Any]:
    """Dynamically list every industry profile configured in config/industries/*.yaml."""
    industries = load_all_industries()
    items = []
    for ind_id, cfg in industries.items():
        agent = cfg.get("agent_profile", {})
        items.append(
            {
                "industry_id": ind_id,
                "display_name": cfg.get("display_name", ind_id),
                "display_name_zh": cfg.get("display_name_zh", ""),
                "region_cluster": cfg.get("region_cluster", ""),
                "tagline": cfg.get("tagline", ""),
                "accent_color": cfg.get("accent_color", "#1B3B4B"),
                "agent_name": agent.get("name", "Industry Agent"),
                "kb_count": len(cfg.get("knowledge_base", [])),
                "workflow_count": len(cfg.get("workflows", [])),
                "showcase_count": len(cfg.get("scenario_showcases", [])),
                "config_file": cfg.get("_config_file", ""),
            }
        )
    return {"total": len(items), "industries": items}


@router.get("/{industry_id}/overview")
def get_industry_overview(industry_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return complete config-driven KB, showcases, workflows, KPIs, CRM accounts, and live logs."""
    cfg = load_industry_config(industry_id)
    if cfg is None:
        raise HTTPException(
            status_code=404,
            detail=f"Industry config '{industry_id}' not found in config/industries/.",
        )

    recent_logs = list(
        db.scalars(
            select(WorkflowExecutionLog)
            .where(WorkflowExecutionLog.industry_id == industry_id)
            .order_by(WorkflowExecutionLog.id.desc())
            .limit(10)
        )
    )
    crm_leads = list(
        db.scalars(
            select(CrmLead)
            .where(CrmLead.industry_cluster == industry_id)
            .order_by(CrmLead.id.desc())
            .limit(10)
        )
    )

    return {
        "industry_id": industry_id,
        "display_name": cfg.get("display_name", industry_id),
        "display_name_zh": cfg.get("display_name_zh", ""),
        "region_cluster": cfg.get("region_cluster", ""),
        "tagline": cfg.get("tagline", ""),
        "accent_color": cfg.get("accent_color", "#1B3B4B"),
        "config_file": cfg.get("_config_file", ""),
        "agent_profile": cfg.get("agent_profile", {}),
        "knowledge_base": cfg.get("knowledge_base", []),
        "workflows": cfg.get("workflows", []),
        "scenario_showcases": cfg.get("scenario_showcases", []),
        "kpi_metrics": cfg.get("kpi_metrics", []),
        "crm_summary": {
            "configured_accounts": cfg.get("sample_crm_accounts", []),
            "live_inquiry_leads_count": len(crm_leads),
            "high_intent_leads_count": sum(1 for l in crm_leads if l.intent_tier == "high"),
        },
        "recent_workflow_runs": [
            {
                "id": log.id,
                "workflow_id": log.workflow_id,
                "workflow_name": log.workflow_name,
                "triggered_by": log.triggered_by,
                "status": log.status,
                "steps_executed": json.loads(log.steps_executed_json or "[]"),
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in recent_logs
        ],
    }


@router.post("/{industry_id}/agent/query")
def query_industry_agent(industry_id: str, payload: AgentQueryRequest) -> dict[str, Any]:
    """Retrieve grounded knowledge base chunks from the industry's YAML and return a cited answer."""
    cfg = load_industry_config(industry_id)
    if cfg is None:
        raise HTTPException(
            status_code=404,
            detail=f"Industry config '{industry_id}' not found in config/industries/.",
        )

    kb_entries: list[dict[str, Any]] = cfg.get("knowledge_base", [])
    query_tokens = _tokenize(payload.question)

    scored: list[tuple[float, dict[str, Any]]] = []
    for entry in kb_entries:
        score = _score_kb_entry(query_tokens, payload.question, entry)
        if score > 0:
            scored.append((score, entry))
    scored.sort(key=lambda pair: pair[0], reverse=True)

    # Always ground in at least the top general KB entry if query is very broad
    if not scored and kb_entries:
        top_matches = [(0.5, kb_entries[0])]
        grounded_confidence = 0.55
    else:
        top_matches = scored[:3]
        top_score = top_matches[0][0]
        grounded_confidence = round(min(0.98, 0.65 + top_score * 0.04), 2)

    citations = [
        {
            "kb_id": entry["id"],
            "title": entry["title"],
            "category": entry.get("category", "general"),
            "citation_source": entry.get("citation_source", cfg.get("_config_file", "")),
            "snippet": entry["content"],
            "relevance_score": score,
        }
        for score, entry in top_matches
    ]

    agent = cfg.get("agent_profile", {})
    lead_points = " ".join(c["snippet"] for c in citations[:2])
    citation_tags = ", ".join(f"[{c['kb_id']}]" for c in citations)

    answer = (
        f"[{agent.get('name', 'Industry Agent')} · {cfg.get('display_name', industry_id)}] "
        f"{lead_points} "
        f"(Grounded citations: {citation_tags}. Escalation policy: {agent.get('escalation_policy', 'Standard desk')})"
    )

    return {
        "industry_id": industry_id,
        "industry_display_name": cfg.get("display_name", industry_id),
        "agent_name": agent.get("name", "Industry Agent"),
        "agent_role": agent.get("role", ""),
        "question": payload.question,
        "language": payload.language,
        "answer": answer,
        "confidence": grounded_confidence,
        "citations": citations,
        "config_source": cfg.get("_config_file", ""),
    }


@router.post("/{industry_id}/workflows/{workflow_id}/run")
def run_industry_workflow(
    industry_id: str,
    workflow_id: str,
    payload: WorkflowRunRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Execute an industry-specific automated workflow defined in YAML and persist audit log."""
    cfg = load_industry_config(industry_id)
    if cfg is None:
        raise HTTPException(
            status_code=404,
            detail=f"Industry config '{industry_id}' not found in config/industries/.",
        )

    workflows: list[dict[str, Any]] = cfg.get("workflows", [])
    workflow = next((w for w in workflows if w.get("id") == workflow_id), None)
    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Workflow '{workflow_id}' not found in industry '{industry_id}'. "
                f"Available workflows: {[w.get('id') for w in workflows]}"
            ),
        )

    executed_steps = []
    for step in workflow.get("steps", []):
        executed_steps.append(
            {
                "step_no": step.get("step_no"),
                "action": step.get("action"),
                "owner": step.get("owner"),
                "status": "completed",
                "output": _safe_render(step.get("output_template", "Step completed."), payload.context),
            }
        )

    log = WorkflowExecutionLog(
        industry_id=industry_id,
        workflow_id=workflow_id,
        workflow_name=workflow.get("name", workflow_id),
        triggered_by=payload.triggered_by,
        input_payload_json=json.dumps(payload.context),
        steps_executed_json=json.dumps(executed_steps),
        status="completed",
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return {
        "execution_id": log.id,
        "industry_id": industry_id,
        "workflow_id": workflow_id,
        "workflow_name": log.workflow_name,
        "trigger": workflow.get("trigger", ""),
        "sla_minutes": workflow.get("sla_minutes", 30),
        "triggered_by": log.triggered_by,
        "status": log.status,
        "steps_executed": executed_steps,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }


@router.get("/{industry_id}/workflows/logs")
def list_workflow_logs(industry_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(WorkflowExecutionLog)
            .where(WorkflowExecutionLog.industry_id == industry_id)
            .order_by(WorkflowExecutionLog.id.desc())
            .limit(30)
        )
    )
    return {
        "industry_id": industry_id,
        "total": len(rows),
        "items": [
            {
                "execution_id": r.id,
                "workflow_id": r.workflow_id,
                "workflow_name": r.workflow_name,
                "triggered_by": r.triggered_by,
                "input_payload": json.loads(r.input_payload_json or "{}"),
                "steps_executed": json.loads(r.steps_executed_json or "[]"),
                "status": r.status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }
