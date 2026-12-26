# One Enterprise, One Profile: Anonymized Pilot Sample (#E-001)

Document Version: 1.0.0
Profile Status: Active Pilot Baseline (100% Synthetic Anonymized Enterprise Record)
Mapped Platform Configs: `config/industries/gold_jewelry.yaml`, `config/craft_rules/jewelry_rules.yaml`, `config/craft_rules/equipment_capabilities.yaml` (`studio_gold_alpha`)

## 1. Enterprise Overview and Anonymization Notice

All names, addresses, staffing numbers, order volumes, and financial figures in this profile represent a synthetic, anonymized coastal craft workshop modeled for platform validation and FDE onboarding reference. No real enterprise secrets, personal identities, tax records, or confidential customer lists are contained in this file.

| Profile Field | Synthetic Pilot Value |
| --- | --- |
| Enterprise Alias | Haibin Precision Craft Co. (Synthetic Sample #E-001) |
| Platform Studio ID | `studio_gold_alpha` (Harbor Gold Atelier Pilot Mapping) |
| Primary Industry Cluster | `gold_jewelry` (Gold and Fine Jewelry Cluster) |
| Regional Cluster Code | `COASTAL-CLUSTER-NORTH` (Anonymized Coastal Craft Hub) |
| Facility Footprint | 1,450 sqm workshop (CAD/wax lab, casting room, filigree bench, setting/QC room) |
| Total Headcount | 42 staff (6 Master Goldsmiths, 14 bench jewelers, 4 CAD/wax technicians, 4 QC/assay leads, 6 dispatch/supply ops, 8 merchandising & foreign-trade reps) |
| Primary Operating Modes | C2M `designer_presale`, `consumer_custom`, `artist_factory_collab`, plus small-batch cross-border B2B wholesale |
| Data Boundary Sign-Off | Zone A accounting/bullion ledger remains off-platform; Zones B/C synced via API |

## 2. Workshop Equipment and Tooling Capability Matrix

Every numeric capability below is mirrored in `config/craft_rules/equipment_capabilities.yaml` under `studio_gold_alpha` so automated manufacturability checks reflect true physical machine limits.

| Equipment / Station | Qty | Technical Envelope / Key Parameter | Platform Config Key |
| --- | --- | --- | --- |
| High-Resolution Wax 3D Printers | 3 | Minimum printable feature `0.15 mm`; build volume `120 x 120 x 100 mm` | `wax_printer_min_feature_mm`, `wax_printer_build_volume_mm` |
| Vacuum Centrifugal Casting Furnaces | 2 | Max flask envelope `95.0 mm` diameter; max batch weight `1,200 g` | `max_casting_flask_mm`, `centrifugal_vacuum_caster`, `max_batch_grams` |
| 4-Axis Micro-Milling CNC Centers | 2 | Master mold cutting, precision bevel bezels, reversible medallion dies | `cnc_axes: 4` |
| Pulsed Nd:YAG Precision Laser Welders | 3 | Multi-part filigree bridge joining and porosity micro-repair | `laser_welder_available: true` |
| Microscope Micro-Pave Setting Benches | 4 | Binocular 40x stone setting for 18K and platinum gallery seats | `micro_pave_setting_station: true` |
| Non-Destructive XRF Purity Spectrometers | 2 | Certified Au999, Au750, Au585, Ag925 export purity verification | Referenced in `JWL-KB-003` and `JWL-KB-005` |
| Ultrasonic & Cold-Enamel Curing Line | 1 | RoHS/nickel-free coastal cyan and jade cold enamel curing (`0.35 to 0.50 mm`) | Referenced in `MERCHANDISE_QUALITY_SPEC.md` |
| Supported Alloys | 4 | `24k_gold` (Au999), `18k_gold` (Au750), `14k_gold` (Au585), `925_silver` (Ag925) | `supported_alloys` |

## 3. Codified Craft Constraints and Rejection Rules

During Phase 1 on-site discovery, the FDE audited 25 recent rework and scrap tickets with Haibin Precision Craft Co.'s Master Goldsmiths and mapped them into `config/craft_rules/jewelry_rules.yaml`.

| Rule ID | Craft Constraint | Hard Reject Floor (`not_manufacturable`) | Revision Trigger (`needs_revision`) | Standard Engineering Mitigation |
| --- | --- | --- | --- | --- |
| `JWL-001` | Casting wall thickness | `< 0.50 mm` | `0.50 mm to 0.79 mm` | Thicken primary shell to `>= 0.80 mm` (`>= 0.90 mm` for Au999) or add inner gallery ribs |
| `JWL-002` | Gemstone prong count vs. carat | `< 4` prongs on stone `>= 0.50 ct` | `< 6` prongs on stone `>= 1.50 ct` | Upgrade to 4-prong or 6-prong cathedral basket, or use 18K seat / bezel in 24K body |
| `JWL-003` | Blind undercut release angle | `> 60 deg` | `46 deg to 60 deg` | Add draft taper `<= 45 deg`, open rear vent gallery, or split into 2 laser-welded halves |
| `JWL-004` | Unsupported filigree wire span | `> 12.0 mm` | `8.1 mm to 12.0 mm` | Insert hidden tie-bars every `<= 8.0 mm` or hand-solder drawn wire post-cast |
| `JWL-005` | Statutory hallmark stamp pad | N/A (handled as `major`) | Flat area `< 4.0 mm^2` | Reserve flat `>= 2.5 mm x 1.6 mm` inner shank or reverse bail pad |
| `JWL-006` | Chasing / repousse relief depth | `> 70%` of base wall | `51% to 70%` of base wall | Cap relief depth at `<= 50%` of wall thickness or add two-stage annealing |
| `JWL-EQ-001` | Wax printer micro-feature floor | `< 0.15 mm` | N/A | Scale up fine lines `>= 0.15 mm` or hand-engrave post-casting |
| `JWL-EQ-002` | Casting flask dimension ceiling | `> 95.0 mm` | N/A | Redesign as hinged or modular segments within `<= 95.0 mm` |

## 4. Core SKU Families and C2M Commercial Structure

| SKU Family | Representative Product | Alloy Options | MOQ | Target Sample SLA | Fabrication Fee Band (Synthetic) |
| --- | --- | --- | --- | --- | --- |
| Family A: Coastal Filigree Pendants | Reversible Guardian Medallion (`HC-JW-01`), lantern openwork charms | Au999, Au750, Ag925 | 1 unit (`consumer_custom`) / 10 units (`designer_presale`) | 5 business days | `$18 to $26 / g` plus spot bullion |
| Family B: Heritage Repousse Bangles | Hand-chased tidal wave cuffs with satin interior hallmark pad | Au999, Au750 | 5 units | 7 business days | `$20 to $28 / g` plus spot bullion |
| Family C: Botanical & Wave Rings | 4-prong and 6-prong sculpted bands with sapphire or jade cabochons | Au750, Au585 | 1 unit | 5 business days | `$14 to $22 / g` plus stone BOM |
| Family D: IP Limited Collector Editions | Serialized dual-guardian medallions (`001/500`) with collector archive hash | Au999, Au750 | 50 units (capped run) | 7 business days | C2M split: 12% IP / 68% Factory / 12% Designer / 8% Platform |

## 5. Diagnosed Operational Pain Points (Baseline Audit)

1. Uncastable Designer Concepts: 34% of external designer 3D files arrived with sub-0.50 mm walls, deep undercuts, or unsupported filigree spans, causing an average of 3.2 back-and-forth CAD revision loops and 14 calendar days before the first wax print.
2. First-Pass Casting Scrap and Porosity Rework: prior to formal pre-casting YAML screening, first-pass casting yield averaged 88.2%, with thin-wall cold shuts accounting for over half of scrap remelts.
3. Manual C2M Settlement Friction: revenue-sharing splits across independent designers, IP holders, and factory bullion fees were reconciled monthly in spreadsheets, producing rounding drift and delayed payouts.
4. Cross-Border Inquiry Drop-Off: English, Japanese, and Spanish wholesale inquiries averaged 26 hours to receive a first technical quote due to manual translation and repeated lookup of EN 1811 nickel and XRF hallmark rules.

## 6. Target Automated Platform Workflows

| Workflow | Trigger | Platform Modules and Endpoints | Expected Operational Change |
| --- | --- | --- | --- |
| Pattern-Backed AI Co-Creation | Merchandiser or external designer starts a new concept | AI Creative Workstation (`/api/v1/workstation/*`) + Pattern Library (`/api/v1/patterns/*`) | Every concept inherits verified `authorization_source` and coastal motif geometry |
| Two-Tier Manufacturability Gate | Concept JSON submitted prior to wax printing | Manufacturability Assistant (`/api/v1/manufacturability/assess`) | Instant YAML screening blocks impossible renders; Master Goldsmith reviews only viable `needs_revision` specs |
| Quote-to-Wax-Sample Fast Track | Approved concept or overseas RFQ | Enterprise AI Service Layer (`quote_to_sample` in `gold_jewelry.yaml`) | Automated BOM summary, gold weight estimate, and wax build slot reservation within 30 minutes |
| C2M Dispatch and Cent-Exact Settlement | Pre-sale or custom order funded | Orders & Ledger Engine (`/api/v1/orders/*`) | Automated state transitions `ordered -> work_order -> dispatched -> qc_passed -> shipped -> settled` with exact integer-cent double-entry split |
| Casting Anomaly Escalation | QC porosity fail or weight variance > 3% | Enterprise Workflow (`order_anomaly_alert`) | Auto-routes 24h laser-weld/recast rework ticket and drafts transparent buyer ETA update within 15 minutes |
| Multilingual Inquiry-to-CRM Loop | Overseas boutique submits storefront RFQ | Global Growth Stack (`/api/v1/growth/*`) + `Aurelia Craft Ops Agent` | Localized storefront SEO + instant lead capture + auto-assigned follow-up task citing `JWL-KB-003` |

## 7. 30-Day Rollout Schedule and Target KPI Scorecard

### 7.1 Four-Week Rollout Plan

- Week 1 (Days 1 to 7): Complete floor discovery, lock Zone A/B/C data boundaries, verify `studio_gold_alpha` machine limits in `equipment_capabilities.yaml`, and ingest 12 authorized coastal wave and lantern patterns.
- Week 2 (Days 8 to 14): Tune `jewelry_rules.yaml`, pass `10/10` alignment on the manufacturability benchmark with Haibin's Chief Goldsmith, and populate `gold_jewelry.yaml` KB citations (`JWL-KB-001` through `JWL-KB-006`).
- Week 3 (Days 15 to 22): Run 15 shadow C2M orders (covering `designer_presale`, `consumer_custom`, `artist_factory_collab`, plus 2 simulated refund/dispute drills) and publish EN/ZH/JA/ES storefront previews.
- Week 4 (Days 23 to 30): Deliver role-based training across all 42 staff roles, execute Go-Live Acceptance Checklist (`GL-01` through `GL-09`), and transition to live C2M production.

### 7.2 Baseline vs. Day-30 Target KPIs (Synthetic Pilot Targets)

| KPI Metric | Pre-Deployment Baseline | Day-30 Pilot Target | Platform Measurement Source |
| --- | --- | --- | --- |
| First-Pass Casting Yield | `88.2%` | `>= 94.5%` | `gold_jewelry.yaml` (`first_pass_cast_yield`) & QC logs |
| Concept-to-Wax-Sample Lead Time | `14.0 days` | `<= 5.5 days` | Work-order timestamp delta (`ordered` to `work_order` sample pass) |
| Automated Manufacturability Benchmark Alignment | Unmeasured (manual) | `>= 90%` (`10/10` on reference set) | `GET /api/v1/manufacturability/benchmark` |
| C2M On-Time Delivery SLA | `91.0%` | `>= 97.0%` | Order state machine `shipped` vs. promised date |
| Revenue-Split Ledger Discrepancy | `~1.8%` manual adjustments | `0 cents` (100% double-entry balanced) | `/api/v1/orders/{id}/ledger` audit |
| Overseas Inquiry First-Response Time | `26 hours` | `<= 15 minutes` | Global Growth CRM inquiry-to-task timestamps |
