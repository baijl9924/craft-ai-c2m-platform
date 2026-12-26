"""Core Test Suite 4: Config-Driven Enterprise Industry Switching & Global Growth SEO/CRM Stack."""

from __future__ import annotations

from app import config_loader


def test_config_driven_industry_switching_and_workflows(client):
    ind_resp = client.get("/api/v1/enterprise/industries")
    assert ind_resp.status_code == 200
    industries = ind_resp.json()["industries"]
    ids = {i["industry_id"] for i in industries}
    assert {"gold_jewelry", "hardwood_furniture", "footwear_apparel"}.issubset(ids)

    # Compare two industries loaded from YAML configs -> zero code duplication, completely distinct domain assets
    ov_jwl = client.get("/api/v1/enterprise/gold_jewelry/overview").json()
    ov_hwd = client.get("/api/v1/enterprise/hardwood_furniture/overview").json()

    assert ov_jwl["agent_profile"]["name"] != ov_hwd["agent_profile"]["name"]
    assert ov_jwl["knowledge_base"][0]["id"].startswith("JWL-KB")
    assert ov_hwd["knowledge_base"][0]["id"].startswith("HWD-KB")
    assert ov_jwl["config_file"].endswith("gold_jewelry.yaml")
    assert ov_hwd["config_file"].endswith("hardwood_furniture.yaml")

    # Query each industry's grounded agent with domain-specific questions
    q_jwl = client.post(
        "/api/v1/enterprise/gold_jewelry/agent/query",
        json={"question": "What is the minimum hallmark area and export assay rule for 18K gold?"},
    )
    assert q_jwl.status_code == 200
    jwl_ans = q_jwl.json()
    assert any(c["kb_id"] == "JWL-KB-003" for c in jwl_ans["citations"])

    q_hwd = client.post(
        "/api/v1/enterprise/hardwood_furniture/agent/query",
        json={"question": "Why does water-based polyurethane fail on high-oil hardwood and what EMC is required?"},
    )
    assert q_hwd.status_code == 200
    hwd_ans = q_hwd.json()
    cited_ids = {c["kb_id"] for c in hwd_ans["citations"]}
    assert "HWD-KB-003" in cited_ids or "HWD-KB-002" in cited_ids

    # Execute YAML-defined workflow on both industries and verify logged persistence
    wf_jwl = client.post(
        "/api/v1/enterprise/gold_jewelry/workflows/quote_to_sample/run",
        json={
            "triggered_by": "pilot_fde",
            "context": {"concept_name": "Wave Medallion", "alloy": "18k_gold", "weight_grams": 7.2, "moq": 15},
        },
    )
    assert wf_jwl.status_code == 200
    wf_data = wf_jwl.json()
    assert wf_data["status"] == "completed"
    assert len(wf_data["steps_executed"]) == 4
    assert "Wave Medallion" in wf_data["steps_executed"][0]["output"]

    logs = client.get("/api/v1/enterprise/gold_jewelry/workflows/logs").json()
    assert logs["total"] >= 1


def test_dynamic_new_industry_yaml_loads_without_code_changes(client, tmp_path, monkeypatch):
    """Prove adding a brand-new YAML file in config/industries/ works with ZERO backend code edits."""
    custom_dir = tmp_path / "industries"
    custom_dir.mkdir()
    (custom_dir / "ceramic_porcelain.yaml").write_text(
        """
industry_id: "ceramic_porcelain"
display_name: "Dehua-Style Blanc-de-Chine Porcelain (Synthetic)"
display_name_zh: "白瓷工艺产业带（测试配置）"
region_cluster: "Synthetic Kiln Hub"
tagline: "High-fire translucent porcelain figurines and C2M tea ware."
accent_color: "#2E6F95"
agent_profile:
  name: "KilnGlaze Agent"
  role: "Porcelain Firing Advisor"
  escalation_policy: "Escalate oversized kilns to Master Ceramicist."
knowledge_base:
  - id: "CER-KB-001"
    title: "High-Fire Reduction Kiln Schedule"
    category: "firing"
    tags: ["kiln", "porcelain", "glaze", "temperature"]
    citation_source: "Synthetic Porcelain SOP v1"
    content: "Translucent white porcelain requires 1310 C reduction firing with 14% clay shrinkage allowance."
workflows:
  - id: "kiln_batch_check"
    name: "Kiln Batch Readiness Check"
    trigger: "New tea-set batch"
    sla_minutes: 20
    steps:
      - step_no: 1
        action: "Verify glaze thickness"
        owner: "KilnGlaze Agent"
        output_template: "Glaze check complete for {concept_name}."
scenario_showcases: []
kpi_metrics: []
sample_crm_accounts: []
""".strip(),
        encoding="utf-8",
    )
    monkeypatch.setattr(config_loader, "INDUSTRIES_DIR", custom_dir)

    resp = client.get("/api/v1/enterprise/industries")
    assert resp.status_code == 200
    assert [i["industry_id"] for i in resp.json()["industries"]] == ["ceramic_porcelain"]

    q = client.post(
        "/api/v1/enterprise/ceramic_porcelain/agent/query",
        json={"question": "What kiln firing temperature and shrinkage does porcelain require?"},
    )
    assert q.status_code == 200
    assert q.json()["citations"][0]["kb_id"] == "CER-KB-001"
    assert "1310 C" in q.json()["answer"]


def test_multilingual_storefront_seo_and_inquiry_to_crm_closed_loop(client):
    # 1. Generate 4-language storefront with complete SEO metadata & sitemap.xml
    site_resp = client.post(
        "/api/v1/growth/sites/generate",
        json={
            "brand_alias": "Harbor Craft Atelier",
            "industry_cluster": "gold_jewelry",
            "languages": ["en", "zh", "ja", "es"],
        },
    )
    assert site_resp.status_code == 201
    site = site_resp.json()
    assert set(site["languages"]) == {"en", "zh", "ja", "es"}
    assert site["seo_audit"]["seo_score"] == 100

    for lang in ("en", "zh", "ja", "es"):
        page = site["pages"][lang]
        seo = page["seo"]
        assert seo["title"]
        assert seo["meta_description"]
        assert "og:title" in seo["og_tags"]
        assert "x-default" in seo["hreflang_alternates"]
        assert seo["json_ld"]["organization"]["@type"] == "Organization"
        assert len(seo["json_ld"]["products"]) >= 1
        assert seo["json_ld"]["products"][0]["@type"] == "Product"
        assert "application/ld+json" in seo["head_html_snippet"]

    assert "<urlset" in site["sitemap_xml"]
    assert 'hreflang="ja"' in site["sitemap_xml"]
    assert 'hreflang="es"' in site["sitemap_xml"]

    # 2. Submit foreign-trade buyer inquiry -> auto-score -> auto-CRM lead -> localized follow-up task
    inq_resp = client.post(
        "/api/v1/growth/inquiries",
        json={
            "buyer_alias": "Haruto Sato (Synthetic)",
            "company_alias": "Ginza Maritime Select KK (Synthetic)",
            "country": "Japan",
            "language": "ja",
            "industry_cluster": "gold_jewelry",
            "inquiry_text": "Need wholesale quote and 18K wave pendant sample, MOQ 30 units with XRF assay report.",
            "estimated_order_cents": 1440000,
        },
    )
    assert inq_resp.status_code == 201
    lead = inq_resp.json()
    assert lead["intent_tier"] == "high"
    assert lead["intent_score"] >= 75
    assert lead["status"] == "followup_scheduled"
    assert lead["followup_task"]["language"] == "ja"
    assert "Ginza Maritime Select KK" in lead["followup_task"]["localized_reply_draft"]

    # 3. Verify lead appears in CRM list and close the loop via follow-up execution
    leads_list = client.get("/api/v1/growth/crm/leads", params={"intent_tier": "high"}).json()
    assert any(item["id"] == lead["id"] for item in leads_list["items"])

    fu_resp = client.post(
        f"/api/v1/growth/crm/leads/{lead['id']}/followup",
        json={
            "action_taken": "Sent Japanese wholesale catalog, 5-day wax sample schedule, and FOB quotation.",
            "channel": "email",
            "notes": "Buyer confirmed sample address in Tokyo.",
            "next_status": "quoted",
        },
    )
    assert fu_resp.status_code == 200
    updated_lead = fu_resp.json()
    assert updated_lead["status"] == "quoted"
    assert len(updated_lead["followup_history"]) == 1
    assert updated_lead["followup_history"][0]["status_after"] == "quoted"
