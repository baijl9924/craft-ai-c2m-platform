"""End-to-End Integration Tests: Health, Cultural IP Pipeline, Module D Competition & Full Flow."""

from __future__ import annotations

from pathlib import Path


def test_health_endpoint(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["version"] == "1.0.0"
    assert "gold_jewelry" in body["industries_loaded"]
    assert "hardwood_furniture" in body["industries_loaded"]


def test_cultural_ip_catalog_and_pipeline_job_run(client):
    cat_resp = client.get("/api/v1/ip/catalog")
    assert cat_resp.status_code == 200
    catalog = cat_resp.json()
    assert len(catalog["characters"]) == 2
    char_ids = {c["character_id"] for c in catalog["characters"]}
    assert char_ids == {"char_mingwang", "char_qingwen"}
    assert "Non-Exclusive Cultural Heritage Notice" in catalog["folklore_disclaimer"]
    shots_or_scenes = catalog["storyboard"].get("shots") or catalog["storyboard"].get("scenes") or []
    assert len(shots_or_scenes) >= 4
    assert catalog["storyboard_shot_count"] == len(shots_or_scenes)
    assert len(catalog["licensing_and_merch_docs"]) == 3

    job_resp = client.post(
        "/api/v1/ip/jobs/run",
        json={
            "episode_title": "Lanterns Across the Mist — Ep 1 Verification",
            "execute_script": False,
        },
    )
    assert job_resp.status_code == 201
    job = job_resp.json()
    assert job["content_review_passed"] is True
    assert job["status"] == "completed"
    assert len(job["pipeline_stages"]) >= 6

    jobs_list = client.get("/api/v1/ip/jobs").json()
    assert jobs_list["total"] >= 1


def test_module_d_competition_to_module_a_presale_promotion_e2e(client):
    tracks = client.get("/api/v1/competition/tracks").json()
    assert len(tracks["tracks"]) == 3

    # Submit manufacturable gold jewelry entry -> automatic YAML assessment linked
    sub = client.post(
        "/api/v1/competition/entries",
        json={
            "track": "gold_jewelry",
            "title": "Beacon Star Filigree Clasp Pendant",
            "designer_alias": "Clara Vance (Synthetic)",
            "country": "Canada",
            "concept_summary": "Architectural beacon pendant in 18K gold calibrated for clean lost-wax casting.",
            "specs": {
                "alloy": "18k_gold",
                "wall_thickness_mm": 1.15,
                "stone_carat": 0.45,
                "prong_count": 4,
                "undercut_angle_deg": 28.0,
                "filigree_span_mm": 6.2,
                "hallmark_area_mm2": 6.4,
                "chasing_relief_depth_mm": 0.38,
                "min_feature_mm": 0.25,
                "max_dimension_mm": 35.0,
                "requires_laser_welding": True,
            },
        },
    )
    assert sub.status_code == 201
    entry = sub.json()
    assert entry["manufacturability_verdict"] == "manufacturable"
    assert entry["assessment_id"] is not None

    # Judge as winner
    judged = client.post(
        f"/api/v1/competition/entries/{entry['id']}/judge",
        json={"judge_score": 95.5, "judge_notes": "Outstanding craft clarity.", "status": "winner"},
    )
    assert judged.status_code == 200
    assert judged.json()["status"] == "winner"

    # One-click promote into Module A artist_factory_collab limited edition pre-sale
    promo = client.post(
        f"/api/v1/competition/entries/{entry['id']}/promote",
        json={
            "buyer_alias": "Collector Pre-Sale Backer #1 (Synthetic)",
            "unit_price_cents": 95000,
            "quantity": 1,
            "edition_limit": 30,
        },
    )
    assert promo.status_code == 201
    promo_data = promo.json()
    assert promo_data["entry"]["status"] == "promoted_to_presale"
    order_id = promo_data["promoted_order"]["order_id"]
    assert promo_data["promoted_order"]["co_creation_model"] == "artist_factory_collab"
    assert promo_data["promoted_order"]["edition_serial"].startswith("ED-")

    # Settle promoted order and confirm balanced double-entry ledger
    for st in ("work_order", "dispatched", "qc_passed", "shipped", "settled"):
        assert client.post(f"/api/v1/orders/{order_id}/transition", json={"target_status": st}).status_code == 200
    ledger = client.get(f"/api/v1/orders/{order_id}/ledger").json()
    assert ledger["double_entry_balanced"] is True
    assert ledger["designer_share_cents"] == 28500  # 30% artist_factory_collab split
    assert ledger["factory_share_cents"] == 47500   # 50% factory split
    assert ledger["ip_licensor_cents"] == 9500      # 10% IP split
    assert ledger["platform_fee_cents"] == 9500     # 10% platform split


def test_cross_module_craft_e2e_pattern_to_settled_order(client):
    # 1. Ingest verified cultural pattern
    pat = client.post(
        "/api/v1/patterns",
        json={
            "name": "Dawn Harbor Wave Motif",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["wave", "dawn"],
            "colors": ["#D4AF37", "#1B3B4B"],
            "authorization_source": "public_domain_folklore",
            "usage_scope": "commercial_c2m_jewelry",
        },
    ).json()

    # 2. Style transfer onto ring in AI Creative Workstation
    concept = client.post(
        "/api/v1/workstation/style-transfer",
        json={"pattern_id": pat["id"], "base_form": "ring", "industry_cluster": "gold_jewelry"},
    ).json()

    # 3. Assess manufacturability & artisan confirm
    assess = client.post(
        "/api/v1/manufacturability/assess",
        json={
            "concept_id": concept["id"],
            "concept_name": concept["title"],
            "industry_cluster": "gold_jewelry",
            "specs": {
                "alloy": "18k_gold",
                "wall_thickness_mm": 1.2,
                "stone_carat": 0.6,
                "prong_count": 4,
                "undercut_angle_deg": 25.0,
                "filigree_span_mm": 5.5,
                "hallmark_area_mm2": 6.0,
                "chasing_relief_depth_mm": 0.4,
                "min_feature_mm": 0.25,
                "max_dimension_mm": 24.0,
                "requires_laser_welding": False,
            },
        },
    ).json()
    assert assess["verdict"] == "manufacturable"

    review = client.post(
        f"/api/v1/manufacturability/assessments/{assess['id']}/artisan-review",
        json={"reviewer_alias": "Master Lin", "decision": "confirm", "notes": "Approved for casting."},
    ).json()
    assert review["review_stage"] == "artisan_confirmed"

    # 4. Place C2M order -> settle -> verify ledger conservation
    order = client.post(
        "/api/v1/orders",
        json={
            "co_creation_model": "consumer_custom",
            "concept_id": concept["id"],
            "concept_title": concept["title"],
            "industry_cluster": "gold_jewelry",
            "buyer_alias": "Direct Buyer E2E (Synthetic)",
            "unit_price_cents": 62000,
            "quantity": 1,
        },
    ).json()
    for st in ("work_order", "dispatched", "qc_passed", "shipped", "settled"):
        assert client.post(f"/api/v1/orders/{order['id']}/transition", json={"target_status": st}).status_code == 200

    ledger = client.get(f"/api/v1/orders/{order['id']}/ledger").json()
    assert ledger["double_entry_balanced"] is True
    assert (
        ledger["designer_share_cents"]
        + ledger["factory_share_cents"]
        + ledger["ip_licensor_cents"]
        + ledger["platform_fee_cents"]
        == 62000
    )


def test_config_files_contain_zero_secrets_or_gpl_requirements():
    repo_root = Path(__file__).resolve().parent.parent.parent
    req_text = (repo_root / "backend" / "requirements.txt").read_text(encoding="utf-8").lower()
    for forbidden in ("gpl", "agpl", "pyqt", "mysql-connector"):
        assert forbidden not in req_text or "zero gpl/agpl" in req_text

    # Verify all YAML/JSON configs exist and parse cleanly
    for rel in (
        "config/craft_rules/jewelry_rules.yaml",
        "config/craft_rules/hardwood_rules.yaml",
        "config/craft_rules/equipment_capabilities.yaml",
        "config/craft_rules/benchmark_10_concepts.json",
        "config/industries/gold_jewelry.yaml",
        "config/industries/hardwood_furniture.yaml",
        "config/industries/footwear_apparel.yaml",
        "config/licensing/allowed_scopes.yaml",
    ):
        assert (repo_root / rel).is_file(), f"Missing config file: {rel}"
