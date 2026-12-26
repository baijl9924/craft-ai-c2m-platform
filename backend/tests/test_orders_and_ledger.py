"""Core Test Suite 3: C2M 3 Co-Creation Models, Full State Machine, Refund/Dispute & Double-Entry Ledger."""

from __future__ import annotations


def test_full_c2m_lifecycle_and_exact_cent_revenue_conservation(client):
    # Use a prime-cent total (33333 cents) to guarantee zero rounding drift
    create_resp = client.post(
        "/api/v1/orders",
        json={
            "co_creation_model": "designer_presale",
            "concept_title": "Prime-Cent Filigree Locket",
            "industry_cluster": "gold_jewelry",
            "buyer_alias": "Nordic Craft Buyer (Synthetic)",
            "designer_alias": "Designer Mei (Synthetic)",
            "unit_price_cents": 11111,
            "quantity": 3,
        },
    )
    assert create_resp.status_code == 201
    order = create_resp.json()
    assert order["total_cents"] == 33333
    assert order["status"] == "ordered"

    # Illegal transition guard: cannot jump directly from ordered -> shipped
    illegal = client.post(
        f"/api/v1/orders/{order['id']}/transition",
        json={"target_status": "shipped", "actor": "rogue_op"},
    )
    assert illegal.status_code == 409

    # Walk the entire valid C2M state machine
    steps = [
        ("work_order", {"notes": "BOM frozen and wax printed"}),
        ("dispatched", {"factory_id": "studio_gold_alpha", "notes": "Assigned to Harbor Gold Atelier"}),
        ("qc_passed", {"qc_score": 98, "qc_notes": "XRF Au750 passed, zero porosity"}),
        ("shipped", {"tracking_code": "DHL-SYN-9988"}),
        ("settled", {"notes": "Buyer confirmed delivery; release settlement"}),
    ]
    for target, extra in steps:
        tr = client.post(
            f"/api/v1/orders/{order['id']}/transition",
            json={"target_status": target, "actor": "c2m_ops", **extra},
        )
        assert tr.status_code == 200, f"Failed transition to {target}: {tr.text}"
        assert tr.json()["status"] == target

    final_order = client.get(f"/api/v1/orders/{order['id']}").json()
    assert final_order["qc_score"] == 98
    assert final_order["tracking_code"] == "DHL-SYN-9988"
    assert len(final_order["state_history"]) == 6

    # Verify exact integer-cent revenue-sharing conservation & double-entry balance
    ledger = client.get(f"/api/v1/orders/{order['id']}/ledger").json()
    assert ledger["double_entry_balanced"] is True
    assert ledger["total_debits_cents"] == 33333
    assert ledger["total_credits_cents"] == 33333
    assert (
        ledger["designer_share_cents"]
        + ledger["factory_share_cents"]
        + ledger["ip_licensor_cents"]
        + ledger["platform_fee_cents"]
        == 33333
    )
    assert ledger["is_settled"] is True


def test_artist_factory_collab_limited_edition_and_collector_archive(client):
    r1 = client.post(
        "/api/v1/orders",
        json={
            "co_creation_model": "artist_factory_collab",
            "concept_title": "Numbered Rosewood Guardian Screen",
            "industry_cluster": "hardwood_furniture",
            "buyer_alias": "Gallery Collector A (Synthetic)",
            "unit_price_cents": 450000,
            "quantity": 1,
            "edition_limit": 2,
        },
    )
    assert r1.status_code == 201
    o1 = r1.json()
    assert o1["edition_serial"].startswith("ED-")
    assert o1["collector_archive"]["archive_hash"]

    # Seed already created 1 collab order, so this is #2 (at limit 2); a 3rd with edition_limit=2 must fail with 409!
    r2 = client.post(
        "/api/v1/orders",
        json={
            "co_creation_model": "artist_factory_collab",
            "concept_title": "Numbered Rosewood Guardian Screen",
            "industry_cluster": "hardwood_furniture",
            "buyer_alias": "Gallery Collector B (Synthetic)",
            "unit_price_cents": 450000,
            "quantity": 1,
            "edition_limit": 2,
        },
    )
    assert r2.status_code == 409
    assert "sold out" in r2.json()["detail"].lower()


def test_post_settlement_refund_reverses_ledger_and_stays_balanced(client):
    order = client.post(
        "/api/v1/orders",
        json={
            "co_creation_model": "consumer_custom",
            "concept_title": "Custom Engraved 24K Bangle",
            "industry_cluster": "gold_jewelry",
            "buyer_alias": "Consumer Buyer X (Synthetic)",
            "unit_price_cents": 75000,
            "quantity": 1,
        },
    ).json()

    for st in ("work_order", "dispatched", "qc_passed", "shipped", "settled"):
        assert client.post(f"/api/v1/orders/{order['id']}/transition", json={"target_status": st}).status_code == 200

    # Post-settlement refund path: settled -> refund_requested -> refunded
    ref_req = client.post(
        f"/api/v1/orders/{order['id']}/transition",
        json={"target_status": "refund_requested", "reason": "Engraving size exchange request"},
    )
    assert ref_req.status_code == 200
    assert ref_req.json()["status"] == "refund_requested"

    ref_done = client.post(
        f"/api/v1/orders/{order['id']}/transition",
        json={"target_status": "refunded", "reason": "Full refund approved"},
    )
    assert ref_done.status_code == 200
    assert ref_done.json()["status"] == "refunded"

    # Terminal state guard: cannot transition out of refunded
    blocked = client.post(
        f"/api/v1/orders/{order['id']}/transition",
        json={"target_status": "settled"},
    )
    assert blocked.status_code == 409

    # Ledger must have reversal entries, zero net stakeholder revenue, and remain 100% double-entry balanced
    ledger = client.get(f"/api/v1/orders/{order['id']}/ledger").json()
    assert ledger["is_refunded"] is True
    assert ledger["double_entry_balanced"] is True
    assert ledger["total_debits_cents"] == 150000  # 75000 settlement + 75000 reversal
    assert ledger["total_credits_cents"] == 150000
    assert ledger["designer_share_cents"] == 0
    assert ledger["factory_share_cents"] == 0
    assert ledger["ip_licensor_cents"] == 0
    assert ledger["platform_fee_cents"] == 0


def test_dispute_mediation_lifecycle_and_platform_ledger_summary(client):
    order = client.post(
        "/api/v1/orders",
        json={
            "co_creation_model": "consumer_custom",
            "concept_title": "Custom Lattice Side Table",
            "industry_cluster": "hardwood_furniture",
            "buyer_alias": "Interior Studio Y (Synthetic)",
            "unit_price_cents": 120000,
            "quantity": 1,
        },
    ).json()

    client.post(f"/api/v1/orders/{order['id']}/transition", json={"target_status": "work_order"})
    client.post(f"/api/v1/orders/{order['id']}/transition", json={"target_status": "dispatched"})

    # Open dispute and resolve -> settled
    d_open = client.post(
        f"/api/v1/orders/{order['id']}/dispute",
        json={"action": "open", "reason": "Timber grain shade clarification requested"},
    )
    assert d_open.status_code == 200
    assert d_open.json()["status"] == "disputed"

    d_res = client.post(
        f"/api/v1/orders/{order['id']}/dispute",
        json={"action": "resolve", "resolution_notes": "Buyer approved kiln swatch photos; proceed to settlement."},
    )
    assert d_res.status_code == 200
    assert d_res.json()["status"] == "resolved"

    settled = client.post(
        f"/api/v1/orders/{order['id']}/transition",
        json={"target_status": "settled", "notes": "Resolved order settled cleanly"},
    )
    assert settled.status_code == 200

    summary = client.get("/api/v1/ledger/summary").json()
    assert summary["double_entry_balanced"] is True
    assert summary["total_debits_cents"] == summary["total_credits_cents"]
    assert summary["total_orders"] >= 4
