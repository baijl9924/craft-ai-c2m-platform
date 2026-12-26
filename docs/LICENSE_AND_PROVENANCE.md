# License Inventory, Dependency Audit, and Data Provenance

Document Version: 1.0.0
Project Root License: MIT License (`LICENSE`)
Compliance Scope: Software Licenses (SPDX), Zero GPL/AGPL Verification, Synthetic Data Provenance, and Public Cultural Heritage Non-Exclusivity

## 1. Root License and Zero GPL/AGPL Application Policy

The Craft AI Co-Creation, Enterprise AI Service Layer, and C2M Platform codebase (`backend/`, `frontend/`, `config/`, `ip_pipeline/`, `docs/`, `scripts/`) is released under the permissive MIT License (`SPDX-License-Identifier: MIT`).

Zero GPL/AGPL Application Dependency Policy: All application libraries declared for the backend (`backend/requirements.txt`), frontend (`frontend/package.json`), and Python media synthesis pipeline use strictly permissive open-source licenses (MIT, BSD-3-Clause, Apache-2.0, ISC, PSF-2.0, or HPND/MIT-CMU). No GPL, AGPL, or SSPL software library is imported, bundled, vendored, or statically/dynamically linked into application source code.

## 2. Backend and Pipeline Python Dependencies (SPDX Inventory)

| Package | Version Constraint | SPDX License | Usage Scope | GPL/AGPL Conflict |
| --- | --- | --- | --- | --- |
| `fastapi` | `>=0.115.0,<1.0.0` | `MIT` | REST API framework and OpenAPI schema generation | None |
| `uvicorn` | `>=0.30.0,<1.0.0` | `BSD-3-Clause` | ASGI application server | None |
| `pydantic` | `>=2.8.0,<3.0.0` | `MIT` | Request/response schema validation | None |
| `PyYAML` | `>=6.0.1,<7.0.0` | `MIT` | Human-editable craft rule, industry, and licensing YAML loader | None |
| `SQLAlchemy` | `>=2.0.30,<3.0.0` | `MIT` | Relational ORM and SQLite persistence layer | None |
| `httpx` | `>=0.27.0,<1.0.0` | `BSD-3-Clause` | Test client and HTTP integration tooling | None |
| `pytest` | `>=8.2.0,<9.0.0` | `MIT` | Automated verification and regression test suite | None |
| `Pillow` (PIL) | System / standard install | `MIT-CMU` (HPND) | Offline frame compositing in `ip_pipeline/pipeline_run.py` | None |
| `numpy` | System / standard install | `BSD-3-Clause` | Deterministic WAV audio synthesis in `ip_pipeline/pipeline_run.py` | None |
| Python Standard Library | Python 3.x | `PSF-2.0` | `hashlib`, `json`, `wave`, `subprocess`, `pathlib`, `re`, `sqlite3` | None |

Note on transitive backend packages: `starlette` (`BSD-3-Clause`), `pydantic-core` (`MIT`), `anyio` (`MIT`), `click` (`BSD-3-Clause`), `h11` (`MIT`), `greenlet` (`MIT`), `pluggy` (`MIT`), and `iniconfig` (`MIT`) are all permissive MIT/BSD packages.

## 3. Frontend Web Application Dependencies (SPDX Inventory)

The React + TypeScript + Vite + Tailwind CSS web frontend uses permissive open-source packages only:

| Package | SPDX License | Role | GPL/AGPL Conflict |
| --- | --- | --- | --- |
| `react` / `react-dom` | `MIT` | Component UI runtime | None |
| `typescript` | `Apache-2.0` | Static type checking | None |
| `vite` / `@vitejs/plugin-react` | `MIT` | Development server and static bundle builder | None |
| `tailwindcss` / `postcss` / `autoprefixer` | `MIT` | Utility-first styling pipeline | None |
| `lucide-react` | `ISC` | Clean vector interface iconography | None |

## 4. External System Media CLI Boundary (`ffmpeg` / `ffprobe`)

The reproducible short-drama pipeline script (`ip_pipeline/pipeline_run.py`) invokes the host operating system's standalone `/usr/bin/ffmpeg` and `/usr/bin/ffprobe` command-line binaries via `subprocess` over standard OS pipes to rasterize SVG assets and mux rendered frames and WAV audio into `ip_pipeline/output/sample_reel.mp4`.

- No FFmpeg C headers, shared libraries (`libavcodec`, `libavformat`), or GPL encoder libraries are compiled into, linked against, or redistributed inside this repository.
- Running a standalone OS command-line utility over pipes maintains a clean process boundary under the MIT license of the platform source code.
- Deployments requiring strictly LGPL-only host media runtimes may install an LGPL-configured FFmpeg build using permissive codecs (for example, `libopenh264` under `BSD-2-Clause` or `libvpx` under `BSD-3-Clause` with native `aac`) without modifying platform application logic.

## 5. Synthetic and Anonymized Data Provenance Statement

Every enterprise profile, workshop studio, designer persona, buyer account, RFQ inquiry, order ledger entry, and competition record included in this repository is 100% synthetic and anonymized:

- Synthetic Pilot Enterprise: `Haibin Precision Craft Co. (Synthetic Sample #E-001)` (`docs/ONE_ENTERPRISE_ONE_PROFILE_SAMPLE.md`).
- Synthetic Pilot Studios: `studio_gold_alpha` (`Harbor Gold Atelier`), `studio_gold_micro` (`Heritage Chasing Bench`), and `workshop_hardwood_beta` (`Southern Timber Craft Workshop`) in `config/craft_rules/equipment_capabilities.yaml`.
- Synthetic CRM Accounts: `Pacific Meridian Boutique (Synthetic)`, `Kuroshio Fine Accessories KK (Synthetic)`, and `Solstice Heritage Jewelers (Synthetic)` in `config/industries/gold_jewelry.yaml`.
- Zero Confidential or Personal Information: No real factory trade secrets, real personal names, real mobile numbers, real email addresses, real customer order exports, or unauthorized third-party commercial trademarks exist anywhere in the codebase, configs, seed data, or documentation.

## 6. Clean-Room Visual Assets and Public Cultural Heritage Non-Exclusivity

All visual character assets, environment artwork, derivative merchandise drawings, scripts, and audio cues under `ip_pipeline/` are original clean-room studio creations governed by `ip_pipeline/assets/asset_manifest.json`:

| Asset ID | File Pair (SVG / PNG) | Authorization Source | Authorized Scope |
| --- | --- | --- | --- |
| `IP-CHAR-01` | `mingwang_turnaround.svg` / `.png` | Original Studio Creation - Clean Room | Short-drama production, derivative merchandising, licensing pitch, digital exhibition |
| `IP-CHAR-02` | `qingwen_turnaround.svg` / `.png` | Original Studio Creation - Clean Room | Short-drama production, derivative merchandising, licensing pitch, digital exhibition |
| `IP-KEY-01` | `dual_guardians_poster.svg` / `.png` | Original Studio Creation - Clean Room | Short-drama production, promotional media, licensing pitch, packaging key art |
| `IP-ENV-01` | `coastal_workshop_bg.svg` / `.png` | Original Studio Creation - Clean Room | Short-drama production, digital exhibition, storyboard layout |
| `IP-MERCH-01` | `merch_pendant_concept.svg` / `.png` | Original Studio Creation - Clean Room | Derivative merchandising, factory prototyping, licensing pitch |
| `IP-MERCH-02` | `merch_woodcarving_concept.svg` / `.png` | Original Studio Creation - Clean Room | Derivative merchandising, factory prototyping, licensing pitch |

Mandatory Public Cultural Heritage Non-Exclusivity Statement: Traditional coastal East Asian maritime folklore prototypes, shared folk guardian archetypes, generic regional decorative idioms, and public religious or heritage site names belong to the public cultural commons and are NOT claimed as exclusive intellectual property. Copyright and commercial licensing claims apply exclusively to the original studio-created visual designs, narrative scripts, synthesized audio tracks, and derivative technical specifications authored in this repository.

Synthetic Media Disclosure: The sample short-drama video (`ip_pipeline/output/sample_reel.mp4`) embeds an unmistakable visual disclosure watermark (`AI-ASSISTED SYNTHETIC REEL | ORIGINAL STUDIO IP`) and container metadata comment, validated by the automated compliance gate (`ip_pipeline/output/content_review.json`).

## 7. Reproducible Verification Commands

Auditors can verify license hygiene, asset integrity, and media compliance locally with the following commands from the repository root:

```bash
# 1. Re-run the clean-room IP short-drama pipeline and verify MP4 + content review gate
python3 ip_pipeline/pipeline_run.py
ffprobe -v error -show_format -show_streams ip_pipeline/output/sample_reel.mp4

# 2. Verify SHA-256 checksums of all SVG and PNG assets against asset_manifest.json
python3 -c "
import hashlib, json
from pathlib import Path
root = Path('ip_pipeline/assets')
manifest = json.loads((root / 'asset_manifest.json').read_text())
for a in manifest['assets']:
    assert hashlib.sha256((root / a['svg_file']).read_bytes()).hexdigest() == a['sha256']
    assert hashlib.sha256((root / a['png_file']).read_bytes()).hexdigest() == a['png_sha256']
print(f'Verified {len(manifest[\"assets\"])} clean-room assets (SVG + PNG SHA-256 match).')
"
```
