"""Core Test Suite 1: Cultural Pattern Licensing Validation, Multimodal Search & Workstation."""

from __future__ import annotations


def test_pattern_rejects_missing_authorization_source(client):
    resp = client.post(
        "/api/v1/patterns",
        json={
            "name": "Unverified Wave Motif",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["wave"],
            "usage_scope": "commercial_c2m_jewelry",
        },
    )
    assert resp.status_code == 422
    assert "authorization_source" in resp.json()["detail"]


def test_pattern_rejects_prohibited_or_unknown_authorization_source(client):
    for bad_source in ("", "   ", "unverified_web_scrape", "random_blog"):
        resp = client.post(
            "/api/v1/patterns",
            json={
                "name": "Scraped Pattern Attempt",
                "industry_cluster": "gold_jewelry",
                "authorization_source": bad_source,
                "usage_scope": "commercial_c2m_jewelry",
            },
        )
        assert resp.status_code == 422, f"Expected 422 for source={bad_source!r}"
        assert "authorization_source" in resp.json()["detail"]


def test_pattern_rejects_missing_or_invalid_usage_scope(client):
    for bad_scope in (None, "", "unlimited_unlicensed_use"):
        payload = {
            "name": "Missing Scope Motif",
            "industry_cluster": "hardwood_furniture",
            "authorization_source": "public_domain_folklore",
        }
        if bad_scope is not None:
            payload["usage_scope"] = bad_scope
        resp = client.post("/api/v1/patterns", json=payload)
        assert resp.status_code == 422
        assert "usage_scope" in resp.json()["detail"]


def test_pattern_valid_ingestion_and_multimodal_filtering(client):
    create_resp = client.post(
        "/api/v1/patterns",
        json={
            "name": "Azure Tide Filigree Band",
            "name_zh": "蔚蓝潮汐花丝带",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["tide", "filigree", "coastal"],
            "colors": ["#1E6091", "#D4AF37"],
            "style_description": "Precision coastal tide arc calibrated for 18K gold ring bands.",
            "authorization_source": "original_commissioned_work",
            "usage_scope": "commercial_c2m_jewelry",
            "provenance_note": "Commissioned pilot motif #2026-A.",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["license_verified"] is True
    assert created["authorization_source"] == "original_commissioned_work"
    assert created["usage_scope"] == "commercial_c2m_jewelry"
    assert "Non-Exclusive Cultural Heritage Notice" in created["folklore_disclaimer"]
    assert "<svg" in created["svg_preview"]

    # Retrieve by ID
    get_resp = client.get(f"/api/v1/patterns/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["code"] == created["code"]

    # Multimodal filter: query + industry_cluster + color + motif_tags + usage_scope
    search_resp = client.get(
        "/api/v1/patterns",
        params={
            "query": "Azure Tide",
            "industry_cluster": "gold_jewelry",
            "color": "#1E6091",
            "motif_tags": "tide,filigree",
            "usage_scope": "commercial_c2m_jewelry",
        },
    )
    assert search_resp.status_code == 200
    items = search_resp.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


def test_workstation_generate_and_style_transfer(client):
    # Generate concept from prompt
    gen_resp = client.post(
        "/api/v1/workstation/generate",
        json={
            "prompt": "Ming coastal wave gold medallion with braided gold border",
            "industry_cluster": "gold_jewelry",
            "base_form": "pendant",
            "material": "18k_gold",
        },
    )
    assert gen_resp.status_code == 201
    concept = gen_resp.json()
    assert "<svg" in concept["svg_preview"]
    assert len(concept["material_variants"]) == 3
    assert len(concept["series_expansion"]) == 3

    # Fetch first seeded pattern and run style transfer onto a hardwood tea table
    patterns = client.get("/api/v1/patterns", params={"industry_cluster": "hardwood_furniture"}).json()["items"]
    assert len(patterns) >= 1
    pat = patterns[0]

    st_resp = client.post(
        "/api/v1/workstation/style-transfer",
        json={
            "pattern_id": pat["id"],
            "base_form": "tea_table",
            "industry_cluster": "hardwood_furniture",
            "intensity": 0.85,
        },
    )
    assert st_resp.status_code == 201
    transferred = st_resp.json()
    assert "<svg" in transferred["svg_preview"]
    assert transferred["applied_pattern"]["id"] == pat["id"]
    assert transferred["applied_pattern"]["usage_scope"] == pat["usage_scope"]

    list_resp = client.get("/api/v1/workstation/concepts")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 5
