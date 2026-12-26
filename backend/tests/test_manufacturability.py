"""Core Test Suite 2: YAML Manufacturability Rules, Equipment Limits, 10/10 Benchmark & Two-Tier Review."""

from __future__ import annotations


def test_rules_and_equipment_loaded_from_yaml(client):
    resp = client.get("/api/v1/manufacturability/rules")
    assert resp.status_code == 200
    data = resp.json()
    assert "gold_jewelry" in data["craft_rules"]
    assert "hardwood_furniture" in data["craft_rules"]
    assert "studio_gold_alpha" in data["equipment_capabilities"]["studios"]
    assert "workshop_hardwood_beta" in data["equipment_capabilities"]["studios"]


def test_benchmark_10_concepts_hits_10_of_10_exact_alignment(client):
    resp = client.post("/api/v1/manufacturability/benchmark")
    assert resp.status_code == 200
    bench = resp.json()

    assert bench["total"] == 10
    assert bench["matched"] == 10
    assert bench["alignment_rate"] == 1.0
    assert bench["counterexamples_total"] == 3
    assert bench["counterexamples_detected"] == 3

    for item in bench["results"]:
        assert item["aligned"] is True, f"Mismatch on {item['concept_id']}: {item}"
        assert item["actual_verdict"] == item["expected_verdict"]
        assert item["actual_violated_rules"] == item["expected_violated_rules"]
        if item["actual_verdict"] != "manufacturable":
            assert len(item["violations"]) >= 1
            assert len(item["modifications"]) >= 1
            for v in item["violations"]:
                assert v["where"]
                assert v["reason"]


def test_assess_equipment_profile_sensitivity_and_two_tier_artisan_review(client):
    specs = {
        "alloy": "18k_gold",
        "wall_thickness_mm": 1.05,
        "stone_carat": 0.4,
        "prong_count": 4,
        "undercut_angle_deg": 30.0,
        "filigree_span_mm": 6.0,
        "hallmark_area_mm2": 5.5,
        "chasing_relief_depth_mm": 0.35,
        "min_feature_mm": 0.25,
        "max_dimension_mm": 40.0,
        "requires_laser_welding": True,
    }

    # On laser-equipped studio_gold_alpha -> manufacturable
    r_alpha = client.post(
        "/api/v1/manufacturability/assess",
        json={
            "concept_name": "Two-Part Wave Brooch",
            "industry_cluster": "gold_jewelry",
            "studio_id": "studio_gold_alpha",
            "specs": specs,
        },
    )
    assert r_alpha.status_code == 200
    a_alpha = r_alpha.json()
    assert a_alpha["verdict"] == "manufacturable"
    assert a_alpha["review_stage"] == "ai_preliminary"

    # Same concept on studio_gold_micro (no laser welder) -> needs_revision (JWL-EQ-003)
    r_micro = client.post(
        "/api/v1/manufacturability/assess",
        json={
            "concept_name": "Two-Part Wave Brooch",
            "industry_cluster": "gold_jewelry",
            "studio_id": "studio_gold_micro",
            "specs": specs,
        },
    )
    assert r_micro.status_code == 200
    a_micro = r_micro.json()
    assert a_micro["verdict"] == "needs_revision"
    assert any(v["rule_id"] == "JWL-EQ-003" for v in a_micro["violations"])

    # Artisan confirms preliminary verdict on alpha
    confirm_resp = client.post(
        f"/api/v1/manufacturability/assessments/{a_alpha['id']}/artisan-review",
        json={
            "reviewer_alias": "Master Zhou (Anonymized)",
            "decision": "confirm",
            "notes": "Confirmed wax wall and laser seam accessibility.",
        },
    )
    assert confirm_resp.status_code == 200
    confirmed = confirm_resp.json()
    assert confirmed["review_stage"] == "artisan_confirmed"
    assert confirmed["artisan_verdict"] == "manufacturable"
    assert confirmed["artisan_reviewer"] == "Master Zhou (Anonymized)"

    # Override without artisan_verdict is rejected with 422
    bad_override = client.post(
        f"/api/v1/manufacturability/assessments/{a_micro['id']}/artisan-review",
        json={"reviewer_alias": "Master Zhou", "decision": "override", "notes": "Missing verdict"},
    )
    assert bad_override.status_code == 422

    # Valid artisan override
    override_resp = client.post(
        f"/api/v1/manufacturability/assessments/{a_micro['id']}/artisan-review",
        json={
            "reviewer_alias": "Master Zhou (Anonymized)",
            "decision": "override",
            "artisan_verdict": "manufacturable",
            "notes": "Will assemble using traditional silver-gold hard torch solder instead of laser.",
        },
    )
    assert override_resp.status_code == 200
    overridden = override_resp.json()
    assert overridden["review_stage"] == "artisan_overridden"
    assert overridden["effective_verdict"] == "manufacturable"
