# Verification Records

Date: 2026-12-26
Platform Version: 1.0.0
Repository Root: `craft-ai-c2m-platform/`

This document records the actual commands executed and observed outputs verifying the frontend production build, backend automated test suite, 10-concept YAML manufacturability benchmark, multi-stage Docker container build and live smoke checks, README-to-OpenAPI route consistency, and SPDX license / secret / PII compliance scans.

## 1. Frontend Production Build (`React 18 + TypeScript + Vite 6 + Tailwind CSS`)

Command:

```bash
cd frontend && npm install --no-audit --no-fund && npm run build
```

Observed result (exit code `0`):

```text
> craft-ai-c2m-frontend@1.0.0 build
> tsc -b && vite build

vite v6.4.6 building for production...
1586 modules transformed.
dist/index.html                   0.78 kB | gzip:  0.50 kB
dist/assets/index-Mr_UrK1i.css   21.67 kB | gzip:  4.90 kB
dist/assets/index-DzghAuj1.js   294.79 kB | gzip: 77.96 kB
built in 18.12s
```

Frontend dependency license scan (`185` Node packages in `package.json` + `package-lock.json` under `--strict-unknown --fail-on-weak-copyleft`):

- Status: `PASS`
- Blocked License Violations: `0`
- Weak Copyleft Warnings: `0`
- Unknown / Unresolved Licenses: `0`
- Secret / PII Findings: `0`

## 2. Backend Automated Test Suite (`pytest`)

Command:

```bash
pytest -v backend/tests
```

Observed result (exit code `0`, `20 passed` in `14.10s`):

```text
backend/tests/test_enterprise_and_growth.py::test_config_driven_industry_switching_and_workflows PASSED [  5%]
backend/tests/test_enterprise_and_growth.py::test_dynamic_new_industry_yaml_loads_without_code_changes PASSED [ 10%]
backend/tests/test_enterprise_and_growth.py::test_multilingual_storefront_seo_and_inquiry_to_crm_closed_loop PASSED [ 15%]
backend/tests/test_ip_and_e2e.py::test_health_endpoint PASSED            [ 20%]
backend/tests/test_ip_and_e2e.py::test_cultural_ip_catalog_and_pipeline_job_run PASSED [ 25%]
backend/tests/test_ip_and_e2e.py::test_module_d_competition_to_module_a_presale_promotion_e2e PASSED [ 30%]
backend/tests/test_ip_and_e2e.py::test_cross_module_craft_e2e_pattern_to_settled_order PASSED [ 35%]
backend/tests/test_ip_and_e2e.py::test_config_files_contain_zero_secrets_or_gpl_requirements PASSED [ 40%]
backend/tests/test_manufacturability.py::test_rules_and_equipment_loaded_from_yaml PASSED [ 45%]
backend/tests/test_manufacturability.py::test_benchmark_10_concepts_hits_10_of_10_exact_alignment PASSED [ 50%]
backend/tests/test_manufacturability.py::test_assess_equipment_profile_sensitivity_and_two_tier_artisan_review PASSED [ 55%]
backend/tests/test_orders_and_ledger.py::test_full_c2m_lifecycle_and_exact_cent_revenue_conservation PASSED [ 60%]
backend/tests/test_orders_and_ledger.py::test_artist_factory_collab_limited_edition_and_collector_archive PASSED [ 65%]
backend/tests/test_orders_and_ledger.py::test_post_settlement_refund_reverses_ledger_and_stays_balanced PASSED [ 70%]
backend/tests/test_orders_and_ledger.py::test_dispute_mediation_lifecycle_and_platform_ledger_summary PASSED [ 75%]
backend/tests/test_patterns_auth.py::test_pattern_rejects_missing_authorization_source PASSED [ 80%]
backend/tests/test_patterns_auth.py::test_pattern_rejects_prohibited_or_unknown_authorization_source PASSED [ 85%]
backend/tests/test_patterns_auth.py::test_pattern_rejects_missing_or_invalid_usage_scope PASSED [ 90%]
backend/tests/test_patterns_auth.py::test_pattern_valid_ingestion_and_multimodal_filtering PASSED [ 95%]
backend/tests/test_patterns_auth.py::test_workstation_generate_and_style_transfer PASSED [100%]
======================== 20 passed, 1 warning in 14.10s ========================
```

## 3. 10-Concept Manufacturability Benchmark Output (10/10 Aligned)

Endpoint verified against live Docker container: `POST /api/v1/manufacturability/benchmark`

Summary: `benchmark_version=1.0`, `matched=10/10`, `alignment_rate=1.0`, `counterexamples_detected=3/3`.

| Concept ID | Industry Cluster | Expected Verdict | Actual Verdict | Violated Rules | Aligned | Counterexample |
| --- | --- | --- | --- | --- | --- | --- |
| `BM-JWL-01` | `gold_jewelry` | `manufacturable` | `manufacturable` | `[]` | `True` | `False` |
| `BM-JWL-02` | `gold_jewelry` | `needs_revision` | `needs_revision` | `['JWL-001', 'JWL-005']` | `True` | `False` |
| `BM-JWL-03` | `gold_jewelry` | `not_manufacturable` | `not_manufacturable` | `['JWL-001', 'JWL-004', 'JWL-EQ-001']` | `True` | `True` |
| `BM-JWL-04` | `gold_jewelry` | `manufacturable` | `manufacturable` | `[]` | `True` | `False` |
| `BM-JWL-05` | `gold_jewelry` | `not_manufacturable` | `not_manufacturable` | `['JWL-002', 'JWL-003', 'JWL-006']` | `True` | `True` |
| `BM-HWD-01` | `hardwood_furniture` | `manufacturable` | `manufacturable` | `[]` | `True` | `False` |
| `BM-HWD-02` | `hardwood_furniture` | `needs_revision` | `needs_revision` | `['HWD-001', 'HWD-005']` | `True` | `False` |
| `BM-HWD-03` | `hardwood_furniture` | `not_manufacturable` | `not_manufacturable` | `['HWD-002', 'HWD-003', 'HWD-EQ-002']` | `True` | `True` |
| `BM-HWD-04` | `hardwood_furniture` | `manufacturable` | `manufacturable` | `[]` | `True` | `False` |
| `BM-HWD-05` | `hardwood_furniture` | `needs_revision` | `needs_revision` | `['HWD-004', 'HWD-EQ-001']` | `True` | `False` |

## 4. Docker Multi-Stage Build and Live Container Smoke Checks

Commands:

```bash
docker compose build
docker compose up -d
bash scripts/verify_all.sh --live http://127.0.0.1:8000
docker compose ps
docker compose down -v
```

Observed results:

- Multi-stage image `craft-ai-c2m-platform:1.0.0` built cleanly (`node:22-slim` frontend stage + `python:3.12-slim` runtime stage).
- Container `craft-ai-c2m-platform-platform-1` reached `Up 43 seconds (healthy)` via built-in healthcheck against `/api/v1/health`.
- Live HTTP smoke suite (`scripts/verify_all.sh --live http://127.0.0.1:8000`) passed all checks (exit code `0`):

```text
=== [1/4] Repository & IP Pipeline Artifact Verification ===
OK: Verified 6 clean-room SVG+PNG asset pairs (SHA-256 matched), sample_reel.mp4 (6211552 bytes), and PASS content review gate.
=== [2/4] Backend Automated Pytest Suite ===
20 passed in 14.10s
=== [3/4] Running Live HTTP Smoke Checks Against http://127.0.0.1:8000 ===
PASS /api/v1/health -> v1.0.0, industries=['footwear_apparel', 'gold_jewelry', 'hardwood_furniture']
PASS GET / -> React SPA HTML served (784 bytes)
PASS /api/v1/workstation -> generated CON-2026-004 & style-transfer CON-2026-005
PASS /api/v1/patterns -> rejected invalid/missing licenses (422) & ingested PAT-COAST-009 (201)
PASS /api/v1/manufacturability/benchmark -> 10/10 aligned, 3/3 counterexamples blocked
PASS /api/v1/orders -> ORD-2026-0004 (ED-2026-0002) settled, double-entry balanced DR=100000 == CR=100000
PASS /api/v1/enterprise -> switched across 3 YAML industry configs, cited Q&A & workflows ok
PASS /api/v1/growth -> 4-language SEO site + inquiry LEAD-2026-0003 -> CRM follow-up closed loop
PASS /api/v1/ip & /api/v1/competition -> catalog, job audit, sample_reel.mp4 (6211552 B), PNG assets & competition ok
=== [4/4] README Documentation-to-Implementation Consistency Audit ===
PASS README consistency -> all 35 documented /api/v1/* endpoints match live OpenAPI schema.
=== ALL VERIFICATION GATES PASSED ===
```

Standalone ephemeral-server mode (`bash scripts/verify_all.sh --skip-pytest`) also passed cleanly with exit code `0`, confirming both live-container and self-booted verification workflows work out of the box.

## 5. License, Zero-GPL, and Secret/PII Compliance Audit

Full-repository scan with resolved Python virtualenv metadata (`212` total components: `185` Node + `26` Python + `1` root `LICENSE`):

```text
HARBOR COMPLIANCE SCAN REPORT
=============================
Status: PASS
Components Scanned: 212
Blocked License Violations: 0
Weak Copyleft Warnings: 1
Unknown / Unresolved Licenses: 0
Secret / PII Findings: 0
Suppressed Synthetic PII Matches: 0

[License Violations]
  None

[Secret & PII Findings]
  None

[Ecosystem Summary]
  node: 185
  python: 26
  repository: 1
```

Notes:
- Root `LICENSE` verified as `MIT`.
- Zero `GPL`, `AGPL`, `SSPL`, or blocked strong-copyleft dependencies across all Python and Node.js packages.
- Single weak-copyleft warning in resolved virtualenv metadata is `certifi` (`MPL-2.0`, standard Mozilla CA certificate bundle used by `httpx`).
- Zero secrets, API tokens, private keys, or real personal identifiers detected across all source, config, script, and documentation files.
