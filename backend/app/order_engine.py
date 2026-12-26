"""C2M Order State Machine, Limited-Edition Provenance, and Double-Entry Revenue Ledger."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, RevenueLedgerEntry, utcnow

CO_CREATION_MODELS = {
    "designer_presale",
    "consumer_custom",
    "artist_factory_collab",
}

# Revenue-sharing basis percentages (exact integer-cent remainder goes to platform_fee_cents)
REVENUE_SPLITS_PCT: dict[str, dict[str, int]] = {
    "designer_presale": {"designer": 25, "factory": 60, "ip_licensor": 5, "platform": 10},
    "consumer_custom": {"designer": 15, "factory": 68, "ip_licensor": 5, "platform": 12},
    "artist_factory_collab": {"designer": 30, "factory": 50, "ip_licensor": 10, "platform": 10},
}

# Strict C2M state machine transitions (illegal transitions rejected with HTTP 409)
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "ordered": {"work_order", "refund_requested", "disputed"},
    "work_order": {"dispatched", "refund_requested", "disputed"},
    "dispatched": {"qc_passed", "refund_requested", "disputed"},
    "qc_passed": {"shipped", "refund_requested", "disputed"},
    "shipped": {"settled", "refund_requested", "disputed"},
    "settled": {"refund_requested", "disputed"},
    "refund_requested": {"refunded", "disputed"},
    "disputed": {"resolved", "refund_requested"},
    "resolved": {"settled", "refunded"},
    "refunded": set(),
}

DEFAULT_FACTORY_BY_CLUSTER: dict[str, tuple[str, str]] = {
    "gold_jewelry": ("studio_gold_alpha", "Harbor Gold Atelier (Anonymized Pilot Studio A)"),
    "hardwood_furniture": ("workshop_hardwood_beta", "Southern Timber Craft Workshop (Anonymized Pilot Studio B)"),
    "footwear_apparel": ("flex_knit_gamma", "Coastal Knit & Footwear Flex-Line (Anonymized Pilot Studio C)"),
}


class OrderTransitionError(Exception):
    """Raised when an order state transition violates the C2M state machine."""

    def __init__(self, message: str, current_status: str, allowed_next: list[str]):
        super().__init__(message)
        self.current_status = current_status
        self.allowed_next = allowed_next


def compute_revenue_split_cents(total_cents: int, co_creation_model: str) -> dict[str, int]:
    """Compute exact integer-cent revenue shares summing 100% to total_cents."""
    pct = REVENUE_SPLITS_PCT.get(co_creation_model, REVENUE_SPLITS_PCT["designer_presale"])
    designer = (total_cents * pct["designer"]) // 100
    factory = (total_cents * pct["factory"]) // 100
    ip_licensor = (total_cents * pct["ip_licensor"]) // 100
    platform = total_cents - designer - factory - ip_licensor
    assert designer + factory + ip_licensor + platform == total_cents
    return {
        "designer_share_cents": designer,
        "factory_share_cents": factory,
        "ip_licensor_cents": ip_licensor,
        "platform_fee_cents": platform,
        "total_cents": total_cents,
    }


def _next_order_number(db: Session) -> str:
    count = db.scalar(select(func.count(Order.id))) or 0
    year = datetime.now(timezone.utc).year
    return f"ORD-{year}-{count + 1:04d}"


def _next_edition_serial(db: Session, edition_limit: int | None) -> tuple[str, str]:
    collab_count = (
        db.scalar(
            select(func.count(Order.id)).where(Order.co_creation_model == "artist_factory_collab")
        )
        or 0
    )
    next_seq = collab_count + 1
    if edition_limit is not None and next_seq > edition_limit:
        raise ValueError(
            f"Limited edition sold out: requested serial #{next_seq} exceeds edition_limit={edition_limit}."
        )
    year = datetime.now(timezone.utc).year
    serial = f"ED-{year}-{next_seq:04d}"
    archive_hash = hashlib.sha256(f"{serial}|artist_factory_collab|{next_seq}".encode("utf-8")).hexdigest()[:32]
    return serial, archive_hash


def create_c2m_order(
    db: Session,
    *,
    co_creation_model: str,
    concept_title: str,
    industry_cluster: str,
    buyer_alias: str,
    unit_price_cents: int,
    quantity: int = 1,
    concept_id: int | None = None,
    designer_alias: str | None = None,
    factory_id: str | None = None,
    factory_name: str | None = None,
    ip_licensor_alias: str | None = None,
    edition_limit: int | None = None,
    delivery_sla_days: int = 14,
    currency: str = "USD",
) -> Order:
    """Create a new C2M order across any of the 3 co-creation models."""
    if co_creation_model not in CO_CREATION_MODELS:
        raise ValueError(
            f"Invalid co_creation_model '{co_creation_model}'. Must be one of {sorted(CO_CREATION_MODELS)}."
        )
    if unit_price_cents <= 0 or quantity <= 0:
        raise ValueError("unit_price_cents and quantity must be positive integers.")

    default_fid, default_fname = DEFAULT_FACTORY_BY_CLUSTER.get(
        industry_cluster, DEFAULT_FACTORY_BY_CLUSTER["gold_jewelry"]
    )
    resolved_fid = factory_id or default_fid
    resolved_fname = factory_name or default_fname

    edition_serial: str | None = None
    collector_archive_hash: str | None = None
    resolved_edition_limit = edition_limit
    if co_creation_model == "artist_factory_collab":
        resolved_edition_limit = edition_limit or 100
        edition_serial, collector_archive_hash = _next_edition_serial(db, resolved_edition_limit)

    now = utcnow()
    total_cents = unit_price_cents * quantity
    order_number = _next_order_number(db)

    history = [
        {
            "from_status": None,
            "to_status": "ordered",
            "timestamp": now.isoformat(),
            "actor": buyer_alias,
            "notes": f"Order placed via {co_creation_model} model.",
        }
    ]

    order = Order(
        order_number=order_number,
        co_creation_model=co_creation_model,
        concept_id=concept_id,
        concept_title=concept_title,
        industry_cluster=industry_cluster,
        buyer_alias=buyer_alias,
        designer_alias=designer_alias or "Studio Co-Creator (Synthetic)",
        factory_id=resolved_fid,
        factory_name=resolved_fname,
        ip_licensor_alias=ip_licensor_alias or "Maritime Folklore Derivative Pool",
        quantity=quantity,
        unit_price_cents=unit_price_cents,
        total_cents=total_cents,
        currency=currency,
        status="ordered",
        edition_serial=edition_serial,
        edition_limit=resolved_edition_limit,
        collector_archive_hash=collector_archive_hash,
        delivery_sla_due=now + timedelta(days=delivery_sla_days),
        state_history_json=json.dumps(history),
    )
    db.add(order)
    db.flush()
    return order


def _has_entry_type(db: Session, order_id: int, entry_type: str) -> bool:
    existing = db.scalar(
        select(func.count(RevenueLedgerEntry.id)).where(
            RevenueLedgerEntry.order_id == order_id,
            RevenueLedgerEntry.entry_type == entry_type,
        )
    )
    return bool(existing and existing > 0)


def post_settlement_entries(db: Session, order: Order) -> list[RevenueLedgerEntry]:
    """Post balanced double-entry revenue-sharing splits when an order settles."""
    if _has_entry_type(db, order.id, "settlement_split"):
        return []

    split = compute_revenue_split_cents(order.total_cents, order.co_creation_model)
    tx_group = f"SETTLE-{order.order_number}"

    entries = [
        RevenueLedgerEntry(
            order_id=order.id,
            transaction_group_id=tx_group,
            entry_type="settlement_split",
            account_role="buyer_escrow",
            account_alias=order.buyer_alias,
            debit_cents=order.total_cents,
            credit_cents=0,
            currency=order.currency,
            memo=f"Release buyer escrow for settled order {order.order_number}",
        ),
        RevenueLedgerEntry(
            order_id=order.id,
            transaction_group_id=tx_group,
            entry_type="settlement_split",
            account_role="designer",
            account_alias=order.designer_alias,
            debit_cents=0,
            credit_cents=split["designer_share_cents"],
            currency=order.currency,
            memo=f"Designer revenue share ({order.co_creation_model})",
        ),
        RevenueLedgerEntry(
            order_id=order.id,
            transaction_group_id=tx_group,
            entry_type="settlement_split",
            account_role="factory",
            account_alias=order.factory_name,
            debit_cents=0,
            credit_cents=split["factory_share_cents"],
            currency=order.currency,
            memo=f"Factory C2M production payout ({order.factory_id})",
        ),
        RevenueLedgerEntry(
            order_id=order.id,
            transaction_group_id=tx_group,
            entry_type="settlement_split",
            account_role="ip_licensor",
            account_alias=order.ip_licensor_alias,
            debit_cents=0,
            credit_cents=split["ip_licensor_cents"],
            currency=order.currency,
            memo="Cultural IP derivative royalty allocation",
        ),
        RevenueLedgerEntry(
            order_id=order.id,
            transaction_group_id=tx_group,
            entry_type="settlement_split",
            account_role="platform",
            account_alias="Craft AI C2M Platform Treasury",
            debit_cents=0,
            credit_cents=split["platform_fee_cents"],
            currency=order.currency,
            memo="Platform settlement & infrastructure service fee",
        ),
    ]
    db.add_all(entries)
    db.flush()
    return entries


def post_refund_reversal_entries(db: Session, order: Order, reason: str) -> list[RevenueLedgerEntry]:
    """Post balanced double-entry refund reversal entries."""
    if _has_entry_type(db, order.id, "refund_reversal"):
        return []

    tx_group = f"REFUND-{order.order_number}"
    was_settled = _has_entry_type(db, order.id, "settlement_split")

    if was_settled:
        split = compute_revenue_split_cents(order.total_cents, order.co_creation_model)
        entries = [
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="designer",
                account_alias=order.designer_alias,
                debit_cents=split["designer_share_cents"],
                credit_cents=0,
                currency=order.currency,
                memo=f"Refund reversal of designer share: {reason}",
            ),
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="factory",
                account_alias=order.factory_name,
                debit_cents=split["factory_share_cents"],
                credit_cents=0,
                currency=order.currency,
                memo=f"Refund reversal of factory payout: {reason}",
            ),
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="ip_licensor",
                account_alias=order.ip_licensor_alias,
                debit_cents=split["ip_licensor_cents"],
                credit_cents=0,
                currency=order.currency,
                memo=f"Refund reversal of IP royalty: {reason}",
            ),
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="platform",
                account_alias="Craft AI C2M Platform Treasury",
                debit_cents=split["platform_fee_cents"],
                credit_cents=0,
                currency=order.currency,
                memo=f"Refund reversal of platform fee: {reason}",
            ),
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="buyer_escrow",
                account_alias=order.buyer_alias,
                debit_cents=0,
                credit_cents=order.total_cents,
                currency=order.currency,
                memo=f"Full post-settlement refund credited back to buyer: {reason}",
            ),
        ]
    else:
        entries = [
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="buyer_escrow",
                account_alias=order.buyer_alias,
                debit_cents=order.total_cents,
                credit_cents=0,
                currency=order.currency,
                memo=f"Cancel pre-settlement escrow hold: {reason}",
            ),
            RevenueLedgerEntry(
                order_id=order.id,
                transaction_group_id=tx_group,
                entry_type="refund_reversal",
                account_role="buyer_refund",
                account_alias=order.buyer_alias,
                debit_cents=0,
                credit_cents=order.total_cents,
                currency=order.currency,
                memo=f"Pre-settlement refund issued to buyer: {reason}",
            ),
        ]

    db.add_all(entries)
    db.flush()
    return entries


def transition_order_status(
    db: Session,
    order: Order,
    target_status: str,
    *,
    actor: str = "c2m_dispatcher",
    notes: str = "",
    factory_id: str | None = None,
    factory_name: str | None = None,
    qc_score: int | None = None,
    qc_notes: str | None = None,
    tracking_code: str | None = None,
    reason: str | None = None,
    resolution_notes: str | None = None,
) -> Order:
    """Validate and apply an order state machine transition, updating ledger automatically."""
    allowed = ALLOWED_TRANSITIONS.get(order.status, set())
    if target_status not in allowed:
        raise OrderTransitionError(
            f"Illegal transition from '{order.status}' to '{target_status}'. Allowed: {sorted(allowed)}",
            current_status=order.status,
            allowed_next=sorted(allowed),
        )

    prev_status = order.status
    now = utcnow()
    order.status = target_status
    order.updated_at = now

    if factory_id:
        order.factory_id = factory_id
    if factory_name:
        order.factory_name = factory_name
    if target_status == "qc_passed":
        order.qc_score = qc_score if qc_score is not None else 96
        order.qc_notes = qc_notes or notes or "All craft & finish QC gates passed."
    if target_status == "shipped":
        order.tracking_code = tracking_code or f"TRK-{order.order_number}"
    if target_status == "refund_requested":
        order.refund_reason = reason or notes or "Buyer requested refund."
    if target_status == "disputed":
        order.dispute_reason = reason or notes or "Order escalated to dispute mediation."
    if target_status == "resolved":
        order.dispute_resolution = resolution_notes or notes or "Dispute mediated and resolved."

    history: list[dict[str, Any]] = json.loads(order.state_history_json or "[]")
    history.append(
        {
            "from_status": prev_status,
            "to_status": target_status,
            "timestamp": now.isoformat(),
            "actor": actor,
            "notes": notes or reason or resolution_notes or f"Transitioned to {target_status}",
        }
    )
    order.state_history_json = json.dumps(history)

    if target_status == "settled":
        post_settlement_entries(db, order)
    elif target_status == "refunded":
        post_refund_reversal_entries(
            db, order, reason or order.refund_reason or "Approved C2M refund"
        )

    db.flush()
    return order


def summarize_order_ledger(db: Session, order: Order) -> dict[str, Any]:
    """Return exact integer-cent ledger breakdown and double-entry balance proof for an order."""
    entries = list(
        db.scalars(
            select(RevenueLedgerEntry)
            .where(RevenueLedgerEntry.order_id == order.id)
            .order_by(RevenueLedgerEntry.id.asc())
        )
    )
    expected_split = compute_revenue_split_cents(order.total_cents, order.co_creation_model)

    total_debits = sum(e.debit_cents for e in entries)
    total_credits = sum(e.credit_cents for e in entries)

    net_by_role: dict[str, int] = {
        "designer": 0,
        "factory": 0,
        "ip_licensor": 0,
        "platform": 0,
    }
    for e in entries:
        if e.account_role in net_by_role:
            net_by_role[e.account_role] += e.credit_cents - e.debit_cents

    has_settlement = any(e.entry_type == "settlement_split" for e in entries)
    has_refund = any(e.entry_type == "refund_reversal" for e in entries)

    # When settled and not refunded, net_by_role equals expected_split.
    # When not yet settled, show projected split alongside 0 posted net.
    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "co_creation_model": order.co_creation_model,
        "order_status": order.status,
        "currency": order.currency,
        "total_cents": order.total_cents,
        "designer_share_cents": net_by_role["designer"] if has_settlement else expected_split["designer_share_cents"],
        "factory_share_cents": net_by_role["factory"] if has_settlement else expected_split["factory_share_cents"],
        "ip_licensor_cents": net_by_role["ip_licensor"] if has_settlement else expected_split["ip_licensor_cents"],
        "platform_fee_cents": net_by_role["platform"] if has_settlement else expected_split["platform_fee_cents"],
        "projected_split": expected_split,
        "net_posted_by_role": net_by_role,
        "is_settled": has_settlement and not has_refund,
        "is_refunded": has_refund,
        "total_debits_cents": total_debits,
        "total_credits_cents": total_credits,
        "double_entry_balanced": total_debits == total_credits,
        "entries": [
            {
                "id": e.id,
                "transaction_group_id": e.transaction_group_id,
                "entry_type": e.entry_type,
                "account_role": e.account_role,
                "account_alias": e.account_alias,
                "debit_cents": e.debit_cents,
                "credit_cents": e.credit_cents,
                "currency": e.currency,
                "memo": e.memo,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in entries
        ],
    }
