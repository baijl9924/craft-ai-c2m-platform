"""Module A4: Pre-Sale / Customization C2M Order State Machine & Double-Entry Revenue Ledger."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, RevenueLedgerEntry
from app.order_engine import (
    ALLOWED_TRANSITIONS,
    REVENUE_SPLITS_PCT,
    OrderTransitionError,
    compute_revenue_split_cents,
    create_c2m_order,
    summarize_order_ledger,
    transition_order_status,
)

router = APIRouter(prefix="/api/v1", tags=["C2M Orders & Revenue Ledger"])


class CreateOrderRequest(BaseModel):
    co_creation_model: str = Field(
        ...,
        description="One of: designer_presale, consumer_custom, artist_factory_collab",
    )
    concept_title: str = Field(..., min_length=2)
    industry_cluster: str = Field(default="gold_jewelry")
    buyer_alias: str = Field(..., min_length=2)
    unit_price_cents: int = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1)
    concept_id: int | None = None
    designer_alias: str | None = None
    factory_id: str | None = None
    factory_name: str | None = None
    ip_licensor_alias: str | None = None
    edition_limit: int | None = Field(default=None, ge=1)
    delivery_sla_days: int = Field(default=14, ge=1, le=120)
    currency: str = Field(default="USD")


class TransitionOrderRequest(BaseModel):
    target_status: str = Field(..., description="Next C2M state machine status")
    actor: str = Field(default="c2m_operator")
    notes: str = Field(default="")
    factory_id: str | None = None
    factory_name: str | None = None
    qc_score: int | None = Field(default=None, ge=0, le=100)
    qc_notes: str | None = None
    tracking_code: str | None = None
    reason: str | None = None
    resolution_notes: str | None = None


class RefundRequest(BaseModel):
    actor: str = Field(default="buyer_support")
    reason: str = Field(default="Buyer initiated C2M refund request")
    complete_immediately: bool = Field(
        default=False,
        description="If true and order is not yet refund_requested, transitions through refund_requested -> refunded.",
    )


class DisputeRequest(BaseModel):
    action: str = Field(default="open", description="'open' or 'resolve'")
    actor: str = Field(default="mediation_desk")
    reason: str = Field(default="Craft specification mismatch reported")
    resolution_notes: str | None = None


def _serialize_order(order: Order) -> dict[str, Any]:
    split = compute_revenue_split_cents(order.total_cents, order.co_creation_model)
    collector_archive = None
    if order.co_creation_model == "artist_factory_collab":
        collector_archive = {
            "edition_serial": order.edition_serial,
            "edition_limit": order.edition_limit,
            "archive_hash": order.collector_archive_hash,
            "authenticity_record": f"Verified C2M Collector Archive #{order.edition_serial}",
        }
    return {
        "id": order.id,
        "order_number": order.order_number,
        "co_creation_model": order.co_creation_model,
        "concept_id": order.concept_id,
        "concept_title": order.concept_title,
        "industry_cluster": order.industry_cluster,
        "buyer_alias": order.buyer_alias,
        "designer_alias": order.designer_alias,
        "factory_id": order.factory_id,
        "factory_name": order.factory_name,
        "ip_licensor_alias": order.ip_licensor_alias,
        "quantity": order.quantity,
        "unit_price_cents": order.unit_price_cents,
        "total_cents": order.total_cents,
        "currency": order.currency,
        "status": order.status,
        "allowed_next_statuses": sorted(ALLOWED_TRANSITIONS.get(order.status, set())),
        "edition_serial": order.edition_serial,
        "edition_limit": order.edition_limit,
        "collector_archive": collector_archive,
        "delivery_sla_due": order.delivery_sla_due.isoformat() if order.delivery_sla_due else None,
        "qc_score": order.qc_score,
        "qc_notes": order.qc_notes,
        "tracking_code": order.tracking_code,
        "refund_reason": order.refund_reason,
        "dispute_reason": order.dispute_reason,
        "dispute_resolution": order.dispute_resolution,
        "revenue_split_preview": split,
        "state_history": json.loads(order.state_history_json or "[]"),
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
    }


@router.get("/orders")
def list_orders(
    status: str | None = Query(default=None),
    co_creation_model: str | None = Query(default=None),
    industry_cluster: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(Order).order_by(Order.id.desc())
    if status:
        stmt = stmt.where(Order.status == status)
    if co_creation_model:
        stmt = stmt.where(Order.co_creation_model == co_creation_model)
    if industry_cluster:
        stmt = stmt.where(Order.industry_cluster == industry_cluster)
    rows = list(db.scalars(stmt))
    return {
        "total": len(rows),
        "revenue_split_rules_pct": REVENUE_SPLITS_PCT,
        "items": [_serialize_order(r) for r in rows],
    }


@router.post("/orders", status_code=201)
def create_order(payload: CreateOrderRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        order = create_c2m_order(
            db,
            co_creation_model=payload.co_creation_model,
            concept_title=payload.concept_title,
            industry_cluster=payload.industry_cluster,
            buyer_alias=payload.buyer_alias,
            unit_price_cents=payload.unit_price_cents,
            quantity=payload.quantity,
            concept_id=payload.concept_id,
            designer_alias=payload.designer_alias,
            factory_id=payload.factory_id,
            factory_name=payload.factory_name,
            ip_licensor_alias=payload.ip_licensor_alias,
            edition_limit=payload.edition_limit,
            delivery_sla_days=payload.delivery_sla_days,
            currency=payload.currency,
        )
    except ValueError as exc:
        msg = str(exc)
        status_code = 409 if "sold out" in msg.lower() else 422
        raise HTTPException(status_code=status_code, detail=msg) from exc

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.get("/orders/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found.")
    return _serialize_order(order)


@router.post("/orders/{order_id}/transition")
def transition_order(
    order_id: int,
    payload: TransitionOrderRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found.")

    try:
        transition_order_status(
            db,
            order,
            payload.target_status,
            actor=payload.actor,
            notes=payload.notes,
            factory_id=payload.factory_id,
            factory_name=payload.factory_name,
            qc_score=payload.qc_score,
            qc_notes=payload.qc_notes,
            tracking_code=payload.tracking_code,
            reason=payload.reason,
            resolution_notes=payload.resolution_notes,
        )
    except OrderTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.post("/orders/{order_id}/refund")
def refund_order(order_id: int, payload: RefundRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found.")

    try:
        if order.status == "refund_requested":
            transition_order_status(db, order, "refunded", actor=payload.actor, reason=payload.reason)
        else:
            transition_order_status(db, order, "refund_requested", actor=payload.actor, reason=payload.reason)
            if payload.complete_immediately:
                transition_order_status(db, order, "refunded", actor=payload.actor, reason=payload.reason)
    except OrderTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.post("/orders/{order_id}/dispute")
def dispute_order(order_id: int, payload: DisputeRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found.")

    target = "resolved" if payload.action == "resolve" else "disputed"
    try:
        transition_order_status(
            db,
            order,
            target,
            actor=payload.actor,
            reason=payload.reason,
            resolution_notes=payload.resolution_notes,
        )
    except OrderTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.get("/orders/{order_id}/ledger")
def get_order_ledger(order_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found.")
    return summarize_order_ledger(db, order)


@router.get("/ledger/summary")
def get_ledger_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Platform-wide double-entry revenue ledger audit summary."""
    entries = list(db.scalars(select(RevenueLedgerEntry).order_by(RevenueLedgerEntry.id.asc())))
    orders = list(db.scalars(select(Order)))

    total_debits = sum(e.debit_cents for e in entries)
    total_credits = sum(e.credit_cents for e in entries)

    net_by_role: dict[str, int] = {
        "designer": 0,
        "factory": 0,
        "ip_licensor": 0,
        "platform": 0,
        "buyer_escrow": 0,
        "buyer_refund": 0,
    }
    for e in entries:
        net_by_role[e.account_role] = net_by_role.get(e.account_role, 0) + (e.credit_cents - e.debit_cents)

    status_counts: dict[str, int] = {}
    gmv_cents = 0
    for o in orders:
        status_counts[o.status] = status_counts.get(o.status, 0) + 1
        gmv_cents += o.total_cents

    return {
        "total_orders": len(orders),
        "orders_by_status": status_counts,
        "gross_order_volume_cents": gmv_cents,
        "total_ledger_entries": len(entries),
        "total_debits_cents": total_debits,
        "total_credits_cents": total_credits,
        "double_entry_balanced": total_debits == total_credits,
        "net_balances_by_role_cents": {
            "designer_share_cents": net_by_role["designer"],
            "factory_share_cents": net_by_role["factory"],
            "ip_licensor_cents": net_by_role["ip_licensor"],
            "platform_fee_cents": net_by_role["platform"],
        },
        "refund_reversal_count": sum(1 for e in entries if e.entry_type == "refund_reversal"),
    }
