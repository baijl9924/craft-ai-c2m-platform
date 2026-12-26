# Forward Deployed Engineer (FDE) On-Site Delivery Handbook

Document Version: 1.0.0
Target Platform: Craft AI Co-Creation, Enterprise AI Service Layer, and C2M Dispatch Platform
Audience: Forward Deployed Engineers (FDEs), Solutions Architects, Cluster Onboarding Leads

## 1. Purpose and Delivery Operating Model

Traditional craft clusters (gold and fine jewelry, classical hardwood furniture, footwear and apparel, ceramic and textile ateliers) rely on tacit workshop knowledge that rarely lives in structured software. The Forward Deployed Engineer (FDE) embeds on site with a pilot enterprise or regional guild cluster for a structured 30-day delivery sprint. The FDE translates verbal master-artisan constraints into human-editable YAML configuration files, establishes safe data boundaries, validates manufacturability accuracy against real shop-floor cases, and trains daily operators until the workshop runs autonomously.

| Phase | Days | Core Objective | Primary Exit Artifact |
| --- | --- | --- | --- |
| Phase 1: Discovery and Decomposition | Days 1 to 5 | Map shop-floor workflows, equipment envelopes, and tacit reject rules | Completed Enterprise Profile (`ONE_ENTERPRISE_ONE_PROFILE_SAMPLE.md` format) |
| Phase 2: Data Boundary and Asset Intake | Days 6 to 10 | Segregate confidential ERP data, verify pattern licenses, sanitize historical samples | Signed Data Boundary Matrix and vetted Pattern Resource batch |
| Phase 3: YAML Configuration Onboarding | Days 11 to 18 | Author industry profile, craft rules, and equipment YAML files without code forks | Validated YAML configs + 10-case benchmark alignment (`>= 90%`) |
| Phase 4: End-to-End Pilot Run | Days 19 to 25 | Process synthetic and real shadow orders through C2M dispatch, QC, and CRM flows | Zero-discrepancy settlement ledger and foreign-trade SLA log |
| Phase 5: Go-Live Acceptance and Enablement | Days 26 to 30 | Conduct role-based workshops, execute cutover checklist, hand off ops runbook | Signed Go-Live Acceptance Certificate |

## 2. On-Site Discovery and Requirement Decomposition

### 2.1 Stakeholder Interview Protocol

During Days 1 to 5, conduct five focused 60-minute discovery sessions on the workshop floor rather than in a boardroom:

1. Workshop General Manager: capture core SKU families, seasonal capacity ceilings, C2M minimum order quantities (MOQ), target margin structure, and top commercial bottlenecks.
2. Master Artisan / Chief Carver / Chief Goldsmith: inspect 10 recent rejected or reworked pieces from the scrap bin. Record the exact geometric cause of failure (wall thickness below casting floor, unsupported filigree bridge, cross-grain tenon fracture, excessive undercut angle).
3. CAD Technician / CNC Operator: export machine capability envelopes (wax printer XY resolution, casting flask diameter, CNC axes and bed dimensions, kiln-drying moisture window, laser welder availability).
4. Production Dispatcher and Merchandiser: trace how an approved concept currently becomes a work order, how gold weight or timber volume variances are tracked, and where QC sign-offs occur.
5. Foreign-Trade Sales Representative: collect anonymized sample overseas inquiries, common buyer compliance questions (hallmarks, XRF assays, FSC/CITES paperwork, shipping terms), and response turnaround gaps.

### 2.2 Translating Tacit Craft Knowledge into Executable Rules

Convert every qualitative artisan rule into a deterministic, testable check before authoring YAML:

| Verbal Artisan Statement | Decomposed Engineering Parameter | Severity Mapping | Target YAML File |
| --- | --- | --- | --- |
| "Walls thinner than half a millimeter collapse in the kiln." | `wall_thickness_mm < 0.50` | `critical` (`not_manufacturable`) | `config/craft_rules/jewelry_rules.yaml` |
| "Under 0.8 mm will bend when the customer wears it." | `wall_thickness_mm < 0.80` | `major` (`needs_revision`) | `config/craft_rules/jewelry_rules.yaml` |
| "Our micro-studio has no laser welder for two-part joints." | `requires_laser_welding == true` vs `laser_welder_available == false` | `major` (reassign studio or redesign) | `config/craft_rules/equipment_capabilities.yaml` |
| "Green wood above 12% moisture cracks after winter shipping." | `timber_emc_pct > 12.0` | `critical` (`not_manufacturable`) | `config/craft_rules/hardwood_rules.yaml` |

## 3. Process and Data Boundary Mapping

Before ingesting any workshop documents into the Enterprise AI knowledge base or Pattern Resource Library, the FDE and enterprise owner must classify every data domain across four strict boundaries.

| Data Zone | Contents | Storage and Visibility Boundary | Platform Handling Policy |
| --- | --- | --- | --- |
| Zone A: Enterprise Confidential (Off-Platform) | Real customer phone numbers, personal tax IDs, raw supplier bullion invoices, private bank credentials, proprietary alloy trade secrets | Remains strictly inside the factory's local accounting or ERP system | Never upload raw Zone A records into AI knowledge bases, prompt logs, or shared platform tables |
| Zone B: Operational C2M Workbench (Tenant-Scoped) | Anonymized buyer aliases, work-order specs, studio capability profiles, QC inspection scores, integer-cent split ledgers | Persisted in platform database (`backend/app/models.py`) scoped by studio ID | Accessible only to authorized dispatchers, merchandisers, and settlement auditors |
| Zone C: Licensed Pattern and IP Library (Controlled) | Verified regional motifs, studio-commissioned vectors, clean-room character designs (`ip_pipeline/assets/`) | Governed by mandatory `authorization_source` and `usage_scope` validation (`config/licensing/allowed_scopes.yaml`) | Ingestion API rejects any asset lacking valid provenance or using prohibited web-scraped sources |
| Zone D: Public Cultural Heritage (Non-Exclusive Commons) | Traditional regional folklore archetypes, generic classical wave/cloud terminology, historical craft names | Openly cited with mandatory non-exclusivity notices | Strictly prohibited from exclusive copyright or trademark claims across all modules |

### 3.1 Process Handoff Boundary (AI Preliminary vs. Human Master Sign-Off)

The platform enforces a two-tier manufacturability governance model:

- Tier 1 (Automated YAML Pre-Screen): immediately evaluates CAD/concept numeric fields via `POST /api/v1/manufacturability/assess` to block obviously impossible designs before human time is wasted.
- Tier 2 (Master Artisan Review): mandatory for all `needs_revision` concepts, custom high-value orders exceeding studio escalation thresholds (for example, gold weight above 150 g or complex 5-axis hand-finished carvings), and Golden Sample sign-off prior to batch dispatch.

## 4. YAML Industry Configuration Onboarding Playbook

A primary design principle of the platform is zero-code onboarding for new factories and adjacent craft verticals. Non-programmer FDEs and operations staff manage four YAML directories under `config/`.

### 4.1 Step 1: Register Workshop Equipment Profile

Open `config/craft_rules/equipment_capabilities.yaml` and add a new anonymized studio block under `studios:`:

```yaml
studios:
  studio_pilot_custom:
    studio_id: "studio_pilot_custom"
    display_name: "Coastal Filigree Workshop (Anonymized Pilot)"
    industry_cluster: "gold_jewelry"
    region_code: "COASTAL-CLUSTER-EAST"
    capabilities:
      wax_printer_min_feature_mm: 0.18
      wax_printer_build_volume_mm: [120, 120, 100]
      max_casting_flask_mm: 90.0
      cnc_axes: 4
      laser_welder_available: true
      centrifugal_vacuum_caster: true
      micro_pave_setting_station: true
      supported_alloys: ["24k_gold", "18k_gold", "925_silver"]
      max_batch_grams: 1000
```

### 4.2 Step 2: Tune Craft Tolerance Rules

Update or add rule entries in `config/craft_rules/jewelry_rules.yaml` or `config/craft_rules/hardwood_rules.yaml`. Each check requires `severity` (`critical` or `major`), `field` (or `computed`), `operator` (`lt`, `gt`, `lte`, `gte`, `eq`), `threshold`, `where`, `reason`, and an actionable `modification` string.

Validate rule accuracy immediately by running the 10-concept benchmark suite (`config/craft_rules/benchmark_10_concepts.json`) via the Manufacturability Assistant UI or `GET /api/v1/manufacturability/benchmark`. Require `10/10` (or at least `>= 90%`) alignment between automated verdicts and Master Artisan ground truth before sign-off.

### 4.3 Step 3: Author or Switch Industry Service Profile

Edit or create `config/industries/<industry_id>.yaml` (following `gold_jewelry.yaml`, `hardwood_furniture.yaml`, or `footwear_apparel.yaml`) containing:

- `industry_id`, `display_name`, `display_name_zh`, `tagline`, and `linked_craft_rules`.
- `agent_profile`: persona name, role, supported languages (`en`, `zh`, `ja`, `es`), system prompt, and human escalation policy.
- `knowledge_base`: verified craft SOPs, MOQ/pricing bands, compliance/export guides, and QC checklists with explicit `citation_source` tags.
- `workflows`: automated multi-step operational routines (such as `quote_to_sample` and `order_anomaly_alert`) with step owners and SLA minutes.
- `kpi_metrics` and anonymized `sample_crm_accounts`.

Reload and verify live switching without restarting or editing Python code:

1. Query `GET /api/v1/enterprise/industries` and confirm the new profile appears.
2. Call `GET /api/v1/enterprise/kb?industry_id=<id>&q=hallmark` to verify citation retrieval.
3. Execute `POST /api/v1/enterprise/workflows/execute` for `quote_to_sample` and confirm structured step outputs return within SLA.

### 4.4 Step 4: Verify Pattern Licensing Policy

Review `config/licensing/allowed_scopes.yaml` to confirm all target commercial scopes (`commercial_c2m_jewelry`, `commercial_c2m_furniture`, `commercial_c2m_apparel`, `cultural_ip_derivative`, `global_cross_border_merchandise`) match the enterprise's licensing mandate. Never remove `unverified_web_scrape` or `copyrighted_commercial_brand` from `prohibited_sources`.

## 5. Go-Live Acceptance Checklist

All items below must pass and receive dual sign-off from the FDE Lead and Enterprise Sponsor before closing Phase 5:

| Check ID | Acceptance Gate | Verification Method | Pass Threshold |
| --- | --- | --- | --- |
| `GL-01` | Platform health and database persistence | `GET /api/v1/health` returns `200 OK` after container restart | 100% uptime and intact SQLite volume |
| `GL-02` | Craft manufacturability benchmark accuracy | Execute `GET /api/v1/manufacturability/benchmark` across 10 reference concepts (including 3 counterexamples) | `>= 9/10` alignment (`10/10` target) |
| `GL-03` | Pattern ingestion provenance enforcement | Attempt to ingest pattern with missing `authorization_source` or `unverified_web_scrape` | Rejected with HTTP `422` |
| `GL-04` | C2M order state machine and revenue split integrity | Run full lifecycle `ordered -> work_order -> dispatched -> qc_passed -> shipped -> settled` plus refund/dispute tests | Exact integer-cent debit/credit balance (`sum == total_cents`) |
| `GL-05` | Config-driven industry switching | Switch live between `gold_jewelry` and `hardwood_furniture` in Enterprise AI UI | Zero code changes; KB, workflows, and KPIs switch cleanly |
| `GL-06` | Multilingual growth and inquiry-to-CRM loop | Submit inquiry via `/api/v1/growth/inquiries` in EN/ZH/JA/ES | Lead created in CRM + follow-up task auto-generated |
| `GL-07` | Cultural IP pipeline and compliance verification | Inspect `ip_pipeline/output/content_review.json` and playable `sample_reel.mp4` | Review gate `PASS`; heritage non-exclusivity visible |
| `GL-08` | Data privacy and zero PII audit | Scan active YAML configs, KB articles, and test fixtures | Zero real phone numbers, personal IDs, or real bank accounts |
| `GL-09` | Role-based operator readiness | Complete live hands-on dry run with all 4 workshop roles | 100% of trainees complete core workflow without FDE prompting |

### 5.1 Rollback and Contingency Protocol

If a YAML configuration change introduces unexpected rule rejections in production, revert to the previous Git-tagged `config/` snapshot (`git restore --source=<tag> config/`) and re-run the benchmark endpoint to restore verified thresholds in under two minutes.

## 6. Role-Based Training Materials and Daily Playbooks

### 6.1 Track A: Master Artisans and CAD Supervisors (90 Minutes)

Learning Objectives: review AI-flagged concepts efficiently, apply Tier 2 artisan sign-off, and propose YAML rule threshold refinements.

- Hands-on Lab 1: Open the Manufacturability Assessment Assistant, run a borderline concept (for example, `0.65 mm` wall thickness in 18K gold), inspect the cited `JWL-001` rule, and record a Tier 2 artisan modification note.
- Hands-on Lab 2: Review a new Pattern Resource submission, confirm the cultural attribution tag and folklore disclaimer, and approve commercial scope tagging.
- Daily Routine: clear the Tier 2 artisan review queue twice daily (10:00 and 15:30) so pre-sale samples stay inside the 5-day SLA.

### 6.2 Track B: Factory Dispatchers and QC Leads (90 Minutes)

Learning Objectives: manage the C2M order state machine, track casting/carving work orders, record QC pass scores, and handle anomaly rework without breaking ledger integrity.

- Hands-on Lab 1: Advance a `designer_presale` order from `ordered` through `work_order`, `dispatched`, `qc_passed`, `shipped`, and `settled`. Inspect the double-entry revenue-sharing ledger.
- Hands-on Lab 2: Trigger an `order_anomaly_alert` workflow when a simulated casting tree exhibits porosity variance, issue a rework ticket, and verify buyer SLA notification output.
- Hands-on Lab 3: Process a simulated `refund_requested -> refunded` and `disputed -> resolved` transition to verify audit trail logging.

### 6.3 Track C: Product Merchandisers and IP Coordinators (60 Minutes)

Learning Objectives: curate AI Creative Workstation concept batches, configure limited-edition pre-sale drops, and verify IP licensing compliance before launch.

- Hands-on Lab 1: Generate a palette/series expansion in the AI Creative Workstation anchored on an authorized coastal wave pattern and submit it directly to Manufacturability Assessment.
- Hands-on Lab 2: Configure an `artist_factory_collab` drop with an edition cap (for example, 500 numbered pendants), verify sequential edition numbering and collector archive hash generation, and confirm packaging includes the public heritage non-exclusivity notice.

### 6.4 Track D: Foreign-Trade Representatives (60 Minutes)

Learning Objectives: publish multilingual product showcases, qualify incoming overseas inquiries, and close follow-up tasks inside the 15-minute first-response SLA.

- Hands-on Lab 1: Preview localized storefront listings in EN, ZH, JA, and ES via the Global Growth Stack and verify generated JSON-LD structured SEO metadata.
- Hands-on Lab 2: Query the Enterprise AI Agent (`Aurelia Craft Ops Agent`) for EU/Japan export assay and EN 1811 nickel compliance guidance citing `JWL-KB-003`.
- Hands-on Lab 3: Triage a newly captured cross-border RFQ in the CRM queue, run the `quote_to_sample` workflow, and update the follow-up task status to closed-won sampling.
