#!/usr/bin/env bash
set -euo pipefail

# End-to-end verification script for Craft AI Co-Creation & C2M Platform.
# Usage:
#   bash scripts/verify_all.sh                        # Runs pytest + IP asset checks + ephemeral local live server smoke tests
#   bash scripts/verify_all.sh --live http://127.0.0.1:8000  # Runs pytest + IP asset checks + live HTTP checks against running URL
#   bash scripts/verify_all.sh --live http://127.0.0.1:18000 --skip-pytest

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LIVE_URL=""
SKIP_PYTEST=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --live)
      LIVE_URL="${2:-}"
      shift 2
      ;;
    --skip-pytest)
      SKIP_PYTEST=1
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

# Resolve Python interpreter (prefer local workspace venv if present)
PYTHON_BIN="python3"
if [[ -x "$ROOT_DIR/.venv/bin/python3" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python3"
elif [[ -x "$ROOT_DIR/../.venv/bin/python3" ]]; then
  PYTHON_BIN="$ROOT_DIR/../.venv/bin/python3"
fi

echo "=== [1/4] Repository & IP Pipeline Artifact Verification ==="
"$PYTHON_BIN" - "$ROOT_DIR" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
assets_dir = root / "ip_pipeline" / "assets"
output_dir = root / "ip_pipeline" / "output"

manifest_path = assets_dir / "asset_manifest.json"
assert manifest_path.is_file(), f"Missing {manifest_path}"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
assets = manifest.get("assets", [])
assert len(assets) >= 6, f"Expected >= 6 assets in manifest, got {len(assets)}"

for a in assets:
    svg_p = assets_dir / a["svg_file"]
    png_p = assets_dir / a["png_file"]
    assert svg_p.is_file(), f"Missing SVG asset: {svg_p}"
    assert png_p.is_file(), f"Missing PNG asset: {png_p}"
    assert hashlib.sha256(svg_p.read_bytes()).hexdigest() == a["sha256"], f"SVG SHA mismatch: {svg_p}"
    assert hashlib.sha256(png_p.read_bytes()).hexdigest() == a["png_sha256"], f"PNG SHA mismatch: {png_p}"

mp4_path = output_dir / "sample_reel.mp4"
srt_path = output_dir / "sample_reel.srt"
review_path = output_dir / "content_review.json"
storyboard_path = output_dir / "storyboard.json"
for p in (mp4_path, srt_path, review_path, storyboard_path):
    assert p.is_file() and p.stat().st_size > 0, f"Missing or empty IP output: {p}"

review = json.loads(review_path.read_text(encoding="utf-8"))
assert review.get("verdict") == "PASS" and review.get("approved_for_render") is True, "Content review gate did not pass"
print(f"OK: Verified {len(assets)} clean-room SVG+PNG asset pairs (SHA-256 matched), sample_reel.mp4 ({mp4_path.stat().st_size} bytes), and PASS content review gate.")
PY

if [[ "$SKIP_PYTEST" -eq 0 ]]; then
  echo "=== [2/4] Backend Automated Pytest Suite ==="
  (cd "$ROOT_DIR" && "$PYTHON_BIN" -m pytest -v backend/tests)
else
  echo "=== [2/4] Backend Automated Pytest Suite (skipped via --skip-pytest) ==="
fi

SERVER_PID=""
TMP_DB=""
cleanup() {
  if [[ -n "$SERVER_PID" ]]; then
    kill "$SERVER_PID" >/dev/null 2>&1 || true
    wait "$SERVER_PID" >/dev/null 2>&1 || true
  fi
  if [[ -n "$TMP_DB" && -f "$TMP_DB" ]]; then
    rm -f "$TMP_DB"
  fi
}
trap cleanup EXIT

if [[ -z "$LIVE_URL" ]]; then
  echo "=== [3/4] Starting Temporary Local Uvicorn Server for Live Smoke Checks ==="
  TMP_DB="$(mktemp /tmp/craft_verify_XXXXXX.db)"
  rm -f "$TMP_DB"
  LIVE_PORT="$("$PYTHON_BIN" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')"
  LIVE_URL="http://127.0.0.1:${LIVE_PORT}"
  (
    cd "$ROOT_DIR/backend"
    CRAFT_PLATFORM_ROOT="$ROOT_DIR" CRAFT_DB_PATH="$TMP_DB" \
      "$PYTHON_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port "$LIVE_PORT" >/tmp/craft_verify_uvicorn.log 2>&1
  ) &
  SERVER_PID=$!

  "$PYTHON_BIN" - "$LIVE_URL" <<'PY'
import sys
import time
import urllib.request

url = sys.argv[1].rstrip("/") + "/api/v1/health"
for _ in range(40):
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            if r.status == 200:
                sys.exit(0)
    except Exception:
        time.sleep(0.25)
print(f"Timed out waiting for {url}", file=sys.stderr)
sys.exit(1)
PY
else
  echo "=== [3/4] Running Live HTTP Smoke Checks Against ${LIVE_URL} ==="
fi

"$PYTHON_BIN" - "$LIVE_URL" "$ROOT_DIR" <<'PY'
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

base = sys.argv[1].rstrip("/")
root = Path(sys.argv[2])


def req(method: str, path: str, payload=None, expected_status=None):
    url = base + path
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=15) as resp:
            status = resp.status
            body = resp.read()
            ctype = resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as err:
        status = err.code
        body = err.read()
        ctype = err.headers.get("Content-Type", "")
    if expected_status is not None:
        if isinstance(expected_status, (tuple, list, set)):
            assert status in expected_status, f"{method} {path}: expected {expected_status}, got {status}: {body[:300]!r}"
        else:
            assert status == expected_status, f"{method} {path}: expected {expected_status}, got {status}: {body[:300]!r}"
    return status, body, ctype


# 1. Health + Frontend SPA root
_, health_b, _ = req("GET", "/api/v1/health", expected_status=200)
health = json.loads(health_b)
assert health["status"] == "ok", health
assert "gold_jewelry" in health["industries_loaded"]
assert "hardwood_furniture" in health["industries_loaded"]
print(f"PASS /api/v1/health -> v{health['version']}, industries={health['industries_loaded']}")

_, root_b, root_ct = req("GET", "/", expected_status=200)
if (root / "frontend" / "dist" / "index.html").is_file():
    assert "text/html" in root_ct and b"<!doctype html>" in root_b.lower(), f"Expected SPA HTML at /, got {root_ct}"
    print(f"PASS GET / -> React SPA HTML served ({len(root_b)} bytes)")
else:
    print("PASS GET / -> API root JSON served (frontend/dist not present locally)")

# 2. Workstation generate + style transfer
_, pat_list_b, _ = req("GET", "/api/v1/patterns", expected_status=200)
pat_list = json.loads(pat_list_b)
assert pat_list["total"] >= 8
first_pat_id = pat_list["items"][0]["id"]

_, gen_b, _ = req(
    "POST",
    "/api/v1/workstation/generate",
    {
        "prompt": "Coastal filigree smoke verification pendant",
        "industry_cluster": "gold_jewelry",
        "base_form": "pendant",
        "pattern_id": first_pat_id,
    },
    expected_status=201,
)
gen_obj = json.loads(gen_b)
assert "<svg" in gen_obj["svg_preview"]

_, st_b, _ = req(
    "POST",
    "/api/v1/workstation/style-transfer",
    {"pattern_id": first_pat_id, "base_form": "ring", "intensity": 0.8},
    expected_status=201,
)
st_obj = json.loads(st_b)
assert "<svg" in st_obj["svg_preview"]
print(f"PASS /api/v1/workstation -> generated {gen_obj['concept_code']} & style-transfer {st_obj['concept_code']}")

# 3. Pattern licensing positive + negative gates
req(
    "POST",
    "/api/v1/patterns",
    {"name": "Blocked Missing License Motif", "industry_cluster": "gold_jewelry"},
    expected_status=422,
)
req(
    "POST",
    "/api/v1/patterns",
    {
        "name": "Blocked Web Scrape Motif",
        "industry_cluster": "gold_jewelry",
        "authorization_source": "unverified_web_scrape",
        "usage_scope": "commercial_c2m_jewelry",
    },
    expected_status=422,
)
_, pat_ok_b, _ = req(
    "POST",
    "/api/v1/patterns",
    {
        "name": "Smoke Verified Coastal Wave Trim",
        "industry_cluster": "gold_jewelry",
        "motif_tags": ["wave", "smoke"],
        "colors": ["#D4AF37", "#142F3D"],
        "authorization_source": "original_commissioned_work",
        "usage_scope": "commercial_c2m_jewelry",
    },
    expected_status=201,
)
pat_ok = json.loads(pat_ok_b)
assert pat_ok["license_verified"] is True
print(f"PASS /api/v1/patterns -> rejected invalid/missing licenses (422) & ingested {pat_ok['code']} (201)")

# 4. Manufacturability 10/10 benchmark
_, bm_b, _ = req("POST", "/api/v1/manufacturability/benchmark", expected_status=200)
bm = json.loads(bm_b)
assert bm["total"] == 10 and bm["matched"] == 10 and bm["alignment_rate"] == 1.0, bm
assert bm["counterexamples_total"] == 3 and bm["counterexamples_detected"] == 3, bm
print(
    f"PASS /api/v1/manufacturability/benchmark -> {bm['matched']}/{bm['total']} aligned, "
    f"{bm['counterexamples_detected']}/{bm['counterexamples_total']} counterexamples blocked"
)

# 5. C2M full lifecycle + Double-entry ledger balance
_, ord_b, _ = req(
    "POST",
    "/api/v1/orders",
    {
        "co_creation_model": "artist_factory_collab",
        "concept_title": "Smoke Collector Wave Pendant",
        "industry_cluster": "gold_jewelry",
        "buyer_alias": "Smoke Collector Vault (Synthetic)",
        "unit_price_cents": 100000,
        "quantity": 1,
        "edition_limit": 50,
    },
    expected_status=201,
)
ord_obj = json.loads(ord_b)
oid = ord_obj["id"]
assert ord_obj["edition_serial"] and ord_obj["collector_archive"]["archive_hash"]
for step in ("work_order", "dispatched", "qc_passed", "shipped", "settled"):
    req("POST", f"/api/v1/orders/{oid}/transition", {"target_status": step}, expected_status=200)
_, led_b, _ = req("GET", f"/api/v1/orders/{oid}/ledger", expected_status=200)
led = json.loads(led_b)
assert led["double_entry_balanced"] is True
assert led["total_debits_cents"] == 100000 and led["total_credits_cents"] == 100000
_, sum_b, _ = req("GET", "/api/v1/ledger/summary", expected_status=200)
led_sum = json.loads(sum_b)
assert led_sum["double_entry_balanced"] is True
print(
    f"PASS /api/v1/orders -> {ord_obj['order_number']} ({ord_obj['edition_serial']}) settled, "
    f"double-entry balanced DR={led['total_debits_cents']} == CR={led['total_credits_cents']}"
)

# 6. Enterprise multi-industry config switch + agent query + workflow
_, inds_b, _ = req("GET", "/api/v1/enterprise/industries", expected_status=200)
inds = json.loads(inds_b)
assert inds["total"] >= 2
for ind_id, q in (
    ("gold_jewelry", "minimum casting wall thickness and MOQ"),
    ("hardwood_furniture", "tenon depth ratio and kiln moisture EMC"),
):
    _, ov_b, _ = req("GET", f"/api/v1/enterprise/{ind_id}/overview", expected_status=200)
    ov = json.loads(ov_b)
    assert len(ov["knowledge_base"]) >= 4
    _, qa_b, _ = req("POST", f"/api/v1/enterprise/{ind_id}/agent/query", {"question": q, "language": "en"}, expected_status=200)
    qa = json.loads(qa_b)
    assert len(qa["citations"]) >= 1
    wf_id = ov["workflows"][0]["id"]
    _, wf_b, _ = req("POST", f"/api/v1/enterprise/{ind_id}/workflows/{wf_id}/run", {"triggered_by": "verify_all", "context": {}}, expected_status=200)
    assert json.loads(wf_b)["status"] == "completed"
print(f"PASS /api/v1/enterprise -> switched across {inds['total']} YAML industry configs, cited Q&A & workflows ok")

# 7. Global Growth multilingual SEO + Inquiry-to-CRM closed loop
_, site_b, _ = req(
    "POST",
    "/api/v1/growth/sites/generate",
    {
        "brand_alias": "Smoke Coastal Atelier (Synthetic)",
        "industry_cluster": "gold_jewelry",
        "languages": ["en", "zh", "ja", "es"],
    },
    expected_status=201,
)
site_obj = json.loads(site_b)
assert set(site_obj["languages"]) == {"en", "zh", "ja", "es"}
assert "<urlset" in site_obj["sitemap_xml"]

_, inq_b, _ = req(
    "POST",
    "/api/v1/growth/inquiries",
    {
        "buyer_alias": "Smoke Overseas Buyer (Synthetic)",
        "company_alias": "Nordic Craft Gallery (Synthetic)",
        "country": "Sweden",
        "language": "en",
        "industry_cluster": "gold_jewelry",
        "inquiry_text": "Requesting MOQ 20 wholesale sample quote with export assay certificates.",
        "estimated_order_cents": 850000,
    },
    expected_status=201,
)
lead = json.loads(inq_b)
_, fu_b, _ = req(
    "POST",
    f"/api/v1/growth/crm/leads/{lead['id']}/followup",
    {"action_taken": "Sent EN technical quote", "channel": "email", "notes": "Smoke check", "next_status": "quoted"},
    expected_status=200,
)
assert json.loads(fu_b)["status"] == "quoted"
print(f"PASS /api/v1/growth -> 4-language SEO site + inquiry {lead['lead_code']} -> CRM follow-up closed loop")

# 8. Cultural IP catalog + job + static MP4/PNG serving + Competition
_, ip_b, _ = req("GET", "/api/v1/ip/catalog", expected_status=200)
ip_cat = json.loads(ip_b)
assert ip_cat["sample_reel"]["available"] is True
assert len(ip_cat["characters"]) == 2
_, job_b, _ = req("POST", "/api/v1/ip/jobs/run", {"episode_title": "Smoke Audit", "execute_script": False}, expected_status=201)
assert json.loads(job_b)["content_review_passed"] is True
_, mp4_b, _ = req("GET", "/static/ip-output/sample_reel.mp4", expected_status=200)
assert len(mp4_b) > 10000
_, png_b, _ = req("GET", "/static/ip-assets/dual_guardians_poster.png", expected_status=200)
assert png_b[:8] == b"\x89PNG\r\n\x1a\n"
_, comp_b, _ = req("GET", "/api/v1/competition/entries", expected_status=200)
assert json.loads(comp_b)["total"] >= 3
print(f"PASS /api/v1/ip & /api/v1/competition -> catalog, job audit, sample_reel.mp4 ({len(mp4_b)} B), PNG assets & competition ok")

# 9. README Doc-Implementation Consistency Check (AC 9)
print("=== [4/4] README Documentation-to-Implementation Consistency Audit ===")
readme_path = root / "README.md"
assert readme_path.is_file(), "README.md is missing"
readme_text = readme_path.read_text(encoding="utf-8")

_, openapi_b, _ = req("GET", "/openapi.json", expected_status=200)
openapi_paths = set(json.loads(openapi_b).get("paths", {}).keys())

# Verify every /api/v1/... endpoint referenced in README matches an active OpenAPI route
documented_api_paths = sorted(set(re.findall(r"/api/v1/[A-Za-z0-9_{}/-]+", readme_text)))
missing_routes = []
for doc_path in documented_api_paths:
    if doc_path in openapi_paths:
        continue
    # Allow concrete examples matching templated OpenAPI paths like /api/v1/enterprise/{industry_id}/overview
    matched = False
    for spec_path in openapi_paths:
        pattern = "^" + re.sub(r"\{[^}]+\}", r"[^/]+", spec_path) + "$"
        if re.match(pattern, doc_path):
            matched = True
            break
    if not matched:
        missing_routes.append(doc_path)

assert not missing_routes, f"README references nonexistent API routes: {missing_routes}"
print(f"PASS README consistency -> all {len(documented_api_paths)} documented /api/v1/* endpoints match live OpenAPI schema.")
PY

echo "=== ALL VERIFICATION GATES PASSED ==="
