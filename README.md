# Craft AI Co-Creation & C2M Platform

Regional Specialty Industry AI Empowerment Platform (Phase 1), delivered under the MIT License. The platform connects an AI Creative Workstation, a compliance-gated Cultural Pattern Resource Library, a YAML-driven Manufacturability Assessment Engine, a C2M Order & Double-Entry Revenue-Sharing Ledger, a config-driven Enterprise AI Service Layer, a Global Growth Stack (multilingual storefront + SEO + cross-border CRM), a Clean-Room Cultural IP Studio, and a Global Co-Creation Competition workflow.

All enterprise profiles, pilot studios, buyer inquiries, orders, and character visual assets in this repository are 100% synthetic and anonymized.

## Core Modules (核心功能模块)

- Module A1, AI Creative Workstation (`backend/app/routers/workstation.py`): deterministic SVG concept generation, verified pattern style transfer, material variants, series expansion, and 1-click handoff to manufacturability checks or C2M orders.
- Module A2, Cultural Pattern Resource Library (`backend/app/routers/patterns.py`): multimodal search by keyword, industry cluster, hex color, motif tags, and usage scope, with mandatory YAML validation of `authorization_source` and `usage_scope` (`config/licensing/allowed_scopes.yaml`).
- Module A3, Manufacturability Assessment Assistant (`backend/app/routers/manufacturability.py`): human-editable YAML craft rules for gold jewelry (`config/craft_rules/jewelry_rules.yaml`) and classical hardwood furniture (`config/craft_rules/hardwood_rules.yaml`), workshop equipment profiles (`config/craft_rules/equipment_capabilities.yaml`), 10-concept benchmark (`config/craft_rules/benchmark_10_concepts.json`, 10/10 exact alignment including 3 non-manufacturable counterexamples), and Two-Tier Master Artisan review sign-off.
- Module A4, Pre-Sale & C2M Factory Dispatch (`backend/app/routers/orders.py`): three co-creation models (`designer_presale`, `consumer_custom`, `artist_factory_collab` with limited-edition serials and collector archive hashes), strict state machine (`ordered -> work_order -> dispatched -> qc_passed -> shipped -> settled`, plus refund and dispute flows), and cent-accurate double-entry revenue-sharing ledger.
- Module B1, Enterprise AI Service Layer (`backend/app/routers/enterprise.py`): zero-code industry switching loaded dynamically from `config/industries/*.yaml` (`gold_jewelry`, `hardwood_furniture`, `footwear_apparel`), cited Industry Agent Q&A, KPI analytics, and automated workflows.
- Module B2, Global Growth Stack (`backend/app/routers/growth.py`): 4-language independent storefront generator (`en`, `zh`, `ja`, `es`) with OpenGraph, `hreflang`, Schema.org JSON-LD, and `sitemap.xml`, paired with cross-border inquiry intent scoring and CRM follow-up tracking.
- Module C, Cultural IP Content Pipeline (`backend/app/routers/ip_pipeline.py`, `ip_pipeline/`): dual maritime guardian characters (`Mingwang` and `Qingwen`), 6 clean-room SVG+PNG visual asset pairs, reproducible FFmpeg short-drama pipeline (`ip_pipeline/pipeline_run.py`) outputting `ip_pipeline/output/sample_reel.mp4` and `sample_reel.srt`, automated content review gate, and licensing templates.
- Module D, Global Co-Creation Competition (`backend/app/routers/competition.py`): competition tracks, manufacturability-linked entry judging, and 1-click promotion into Module A `artist_factory_collab` limited-edition pre-sale.

## One-Command Docker Launch (一键启动)

```bash
docker compose up --build
```

Open `http://localhost:8000` in a browser to access the React SPA, or `http://localhost:8000/docs` for interactive OpenAPI documentation. To bind a custom host port when `8000` is already in use:

```bash
PORT=18000 docker compose up --build -d
```

Stop and remove containers cleanly:

```bash
docker compose down
```

## Local Development (本地开发)

Backend (Python 3.11+ / 3.12):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Frontend (Node.js 22+):

```bash
cd frontend
npm install
npm run dev
```

Build the production frontend bundle served automatically by FastAPI at `/`:

```bash
cd frontend
npm run build
```

## Automated Verification (一键验证)

Run the backend pytest suite, IP asset SHA-256 checks, live HTTP smoke suite across all modules, and README endpoint consistency audit:

```bash
bash scripts/verify_all.sh
```

Run live smoke checks against an already running container or server:

```bash
bash scripts/verify_all.sh --live http://127.0.0.1:8000
```

Run the backend unit and integration test suite directly:

```bash
pytest -v backend/tests
```

Re-run the clean-room Cultural IP short-drama pipeline:

```bash
python3 ip_pipeline/pipeline_run.py
```

## API Reference (核心接口)

| Module | Method | Endpoint | Purpose |
| --- | --- | --- | --- |
| System | `GET` | `/api/v1/health` | Health status, version, and dynamically loaded industry clusters |
| A1 Workstation | `POST` | `/api/v1/workstation/generate` | Generate deterministic SVG craft concept, variants, and series |
| A1 Workstation | `POST` | `/api/v1/workstation/style-transfer` | Apply a verified pattern onto a target silhouette |
| A1 Workstation | `GET` | `/api/v1/workstation/concepts` | List saved design concepts |
| A1 Workstation | `GET` | `/api/v1/workstation/concepts/{concept_id}` | Fetch single concept with applied pattern provenance |
| A2 Patterns | `GET` | `/api/v1/patterns/licensing-policy` | Return active YAML authorization sources and usage scopes |
| A2 Patterns | `GET` | `/api/v1/patterns` | Search patterns by keyword, cluster, hex color, tags, and scope |
| A2 Patterns | `POST` | `/api/v1/patterns` | Ingest a pattern (HTTP 422 if licensing fields are missing/invalid) |
| A2 Patterns | `GET` | `/api/v1/patterns/{pattern_id}` | Fetch single cultural pattern record |
| A3 Craft Rules | `GET` | `/api/v1/manufacturability/rules` | Return YAML craft rules and workshop equipment profiles |
| A3 Craft Rules | `POST` | `/api/v1/manufacturability/assess` | Run Tier-1 AI preliminary manufacturability assessment |
| A3 Craft Rules | `GET` | `/api/v1/manufacturability/assessments` | List stored manufacturability assessments |
| A3 Craft Rules | `POST` | `/api/v1/manufacturability/assessments/{assessment_id}/artisan-review` | Record Tier-2 master artisan confirmation or override |
| A3 Craft Rules | `POST` | `/api/v1/manufacturability/benchmark` | Run the 10-concept manufacturability benchmark (10/10 aligned) |
| A4 C2M Orders | `GET` | `/api/v1/orders` | List C2M orders and revenue split schedules |
| A4 C2M Orders | `POST` | `/api/v1/orders` | Create order (`designer_presale`, `consumer_custom`, `artist_factory_collab`) |
| A4 C2M Orders | `POST` | `/api/v1/orders/{order_id}/transition` | Advance C2M state machine (auto-posts ledger on `settled`) |
| A4 C2M Orders | `POST` | `/api/v1/orders/{order_id}/refund` | Request or complete refund with double-entry reversal |
| A4 C2M Orders | `POST` | `/api/v1/orders/{order_id}/dispute` | Open or resolve C2M order mediation dispute |
| A4 C2M Orders | `GET` | `/api/v1/orders/{order_id}/ledger` | Retrieve order double-entry journal lines and balance proof |
| A4 C2M Orders | `GET` | `/api/v1/ledger/summary` | Platform-wide double-entry revenue ledger audit summary |
| B1 Enterprise | `GET` | `/api/v1/enterprise/industries` | List industry profiles discovered in `config/industries/*.yaml` |
| B1 Enterprise | `GET` | `/api/v1/enterprise/{industry_id}/overview` | Load industry KB, agent persona, workflows, showcases, and KPIs |
| B1 Enterprise | `POST` | `/api/v1/enterprise/{industry_id}/agent/query` | Ask the industry agent and receive grounded KB citations |
| B1 Enterprise | `POST` | `/api/v1/enterprise/{industry_id}/workflows/{workflow_id}/run` | Execute a YAML-defined industry automation workflow |
| B2 Growth | `POST` | `/api/v1/growth/sites/generate` | Generate EN/ZH/JA/ES independent site with SEO and `sitemap.xml` |
| B2 Growth | `GET` | `/api/v1/growth/sites` | List generated multilingual storefronts |
| B2 Growth | `POST` | `/api/v1/growth/inquiries` | Submit overseas buyer inquiry and score intent into CRM |
| B2 Growth | `GET` | `/api/v1/growth/crm/leads` | List cross-border CRM leads |
| B2 Growth | `POST` | `/api/v1/growth/crm/leads/{lead_id}/followup` | Log multilingual CRM follow-up action |
| C Cultural IP | `GET` | `/api/v1/ip/catalog` | Return characters, visual assets, storyboard, review gate, and docs |
| C Cultural IP | `POST` | `/api/v1/ip/jobs/run` | Audit or run the reproducible short-drama pipeline |
| C Cultural IP | `GET` | `/api/v1/ip/jobs` | List cultural IP pipeline job runs |
| D Competition | `GET` | `/api/v1/competition/tracks` | List global co-creation competition tracks |
| D Competition | `GET` | `/api/v1/competition/entries` | List competition submissions |
| D Competition | `POST` | `/api/v1/competition/entries` | Submit entry with automatic YAML manufacturability screening |
| D Competition | `POST` | `/api/v1/competition/entries/{entry_id}/judge` | Record judge score and shortlisted/winner status |
| D Competition | `POST` | `/api/v1/competition/entries/{entry_id}/promote` | Promote winning entry into Module A limited-edition pre-sale |

## Repository Structure & Documentation (目录与文档)

- `backend/`: FastAPI application, SQLAlchemy models, YAML rule engine, C2M state machine, and pytest test suite (`backend/tests/`).
- `frontend/`: React 18 + TypeScript + Vite 6 + Tailwind CSS single-page application.
- `config/`: non-programmer editable YAML/JSON craft rules, equipment profiles, industry configs, and licensing policies.
- `ip_pipeline/`: clean-room character sheets (`assets/`), reproducible FFmpeg short-drama script (`pipeline_run.py`), rendered reel (`output/sample_reel.mp4`), and licensing manuals (`docs/`).
- `docs/FDE_DELIVERY_HANDBOOK.md`: Forward-Deployed Engineer onboarding and industry YAML rollout guide.
- `docs/ONE_ENTERPRISE_ONE_PROFILE_SAMPLE.md`: anonymized synthetic enterprise diagnostic profile sample.
- `docs/COMPETITION_OPERATIONS_PACKAGE.md`: global co-creation competition operations package.
- `docs/LICENSE_AND_PROVENANCE.md`: full SPDX dependency inventory, zero-GPL compliance record, and data provenance statement.
- `docs/VERIFICATION_RECORDS.md`: executed test, benchmark, Docker live smoke, and compliance scan outputs.

## License & Heritage Notice (许可与非排他声明)

Released under the MIT License (`LICENSE`). All application dependencies in `backend/requirements.txt` and `frontend/package.json` use strictly permissive open-source licenses (MIT, BSD, Apache-2.0, ISC, PSF) with zero GPL or AGPL dependencies.

Traditional coastal East Asian maritime folklore archetypes and public intangible cultural heritage symbols belong to the public cultural commons and are not claimed as exclusive intellectual property. Original character designs, scripts, software code, and derivative technical specifications created in this repository remain covered under the repository license and licensing templates.
