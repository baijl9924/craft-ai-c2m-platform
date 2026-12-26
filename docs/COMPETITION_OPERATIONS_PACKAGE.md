# Global Design Co-Creation Competition Operations Package (Module D)

Document Version: 1.0.0
Competition Program Title: Global Coastal Craft and Cultural IP Co-Creation Challenge 2026
API Integration: `/api/v1/competition/*` (`backend/app/routers/competition.py`) and `/api/v1/orders/*` (Module A C2M Pre-Sale)

## 1. Program Mandate, Brand-Neutral Governance, and Cultural Heritage Policy

This operations package defines the end-to-end execution playbook for running an international craft co-creation design competition that converts global creative talent into manufacturable, limited-edition C2M products across coastal craft clusters.

Governance and Sponsor Neutrality: All organizer, guild, and venue fields use bracketed placeholders (`[ORGANIZING COMMITTEE]`, `[HOST CRAFT CLUSTER]`, `[PARTICIPATING GUILD STUDIO]`). No real third-party commercial brand names, real sponsor endorsements, or personal contact records are embedded in this manual.

Public Cultural Heritage Non-Exclusivity Rule: Competition briefs inspired by traditional coastal maritime folklore, classical joinery, or regional textile motifs explicitly recognize that traditional cultural archetypes and religious or heritage site names belong to the public cultural commons. Entrants claim copyright solely in their original contemporary product designs, and Track 3 derivatives of Mingwang (明望) and Qingwen (清闻) must carry the mandatory public heritage notice from `CHARACTER_DESIGN_MANUAL.md`.

## 2. Competition Tracks, Eligibility, and Submission Dossier

The competition operates across three structured tracks matching `GET /api/v1/competition/tracks`:

| Track ID | Track Title | Target Prize Pool (Placeholder Budget) | Mandatory Manufacturability Gate | Commercial Handoff Path |
| --- | --- | --- | --- | --- |
| `gold_jewelry` | Track 1: Coastal Gold and Filigree Wearables | `$15,000` (`[CURRENCY / SPONSOR POOL]`) | Must pass `config/craft_rules/jewelry_rules.yaml` casting, prong, filigree, and hallmark tolerances | Direct Module A `artist_factory_collab` limited-edition pre-sale (up to 30% designer split) |
| `hardwood_furniture` | Track 2: Contemporary Mortise-and-Tenon Living | `$20,000` (`[CURRENCY / SPONSOR POOL]`) | Must pass `config/craft_rules/hardwood_rules.yaml` joinery depth, EMC, and CNC/hand-carving checks | Direct Module A `artist_factory_collab` numbered heirloom run |
| `cultural_ip_merch` | Track 3: Mingwang and Qingwen Cultural IP Merchandise | `$10,000` (`[CURRENCY / SPONSOR POOL]`) | Must comply with `MERCHANDISE_QUALITY_SPEC.md` and non-exclusive folklore disclaimer | Featured on multilingual independent storefront (EN/ZH/JA/ES) and global collector drop |

### 2.1 Mandatory Submission Dossier

Every entry submitted via `POST /api/v1/competition/entries` must include:

- Anonymized designer alias and country/region (no personal identity or studio logos embedded inside judging slides).
- Concept summary (150 to 400 words) explaining craft inspiration, functional ergonomics, and material sourcing.
- Orthographic visuals or CAD views plus structured numeric `specs` JSON (wall thickness, stone carat/prongs, undercut angle, timber tenon depth, or merchandise material dimensions).
- AI-Assistance Disclosure Statement declaring whether AI creative tools (such as the platform's AI Creative Workstation) were used during ideation or surface pattern exploration.
- Signed Originality and Clean-Room Undertaking confirming zero unauthorized third-party brand logos or scraped copyrighted artwork.

## 3. Double-Blind Judging Protocol and Scoring Rubric

### 3.1 Blinding and Conflict-of-Interest Controls

- Upon submission, the platform assigns an opaque entry code (`CMP-2026-001`, `CMP-2026-002`, etc.).
- Jury packets display only `entry_code`, track, concept summary, visual boards, and automated manufacturability pre-screen report. Designer names, institutions, and nationalities remain masked until final tally lock.
- Panel Composition (7 voting judges per track): 2 Master Artisans (craft authenticity and workshop feasibility), 2 International Industrial/Product Designers, 2 Merchandising/C2M Commercial Buyers, and 1 Cultural Heritage Scholar (compliance and respectful storytelling).
- Any juror with a prior commercial, academic, or familial link to an entrant must recuse themselves from scoring that entry; the remaining six scores are normalized.

### 3.2 100-Point Weighted Evaluation Rubric

Judges record final composite scores (`0.0 to 100.0`) and qualitative feedback via `POST /api/v1/competition/entries/{entry_id}/judge`.

| Criterion | Weight | 90 to 100 (Exemplary) | 70 to 89 (Strong) | Below 70 (Needs Work) |
| --- | --- | --- | --- | --- |
| Manufacturability and Craft Fidelity | 30% | Passes all YAML craft rules cleanly (`manufacturable`); respects alloy/timber physics and studio equipment limits | Minor `needs_revision` flags easily resolved with CAD adjustment during prototyping | Violates hard physical tolerances (`not_manufacturable`) without viable rework path |
| Cultural Originality and Respect | 25% | Fresh contemporary reinterpretation of coastal craft idioms; full public-heritage compliance | Coherent thematic link with clean visual storytelling | Generic cliche, derivative copy, or improper religious/sacred appropriation |
| Commercial C2M Viability | 25% | Clear target collector/retail price band, compelling limited-edition narrative, realistic BOM | Viable niche appeal with moderate production complexity | Unclear buyer value or prohibitive unit fabrication cost |
| Material Ethics and Durability | 10% | Responsible bullion/FSC/CITES material selection, chemical safety compliance, heirloom longevity | Meets baseline statutory standards | Fragile structure or unverified restricted material |
| Presentation and Spec Clarity | 10% | Complete dimensional callouts, clean renders, transparent AI-assistance disclosure | Clear intent with minor missing secondary dimensions | Ambiguous geometry or incomplete dossier |

Shortlisting Threshold: Entries scoring `>= 78.0` and holding a manufacturability verdict of `manufacturable` or remediated `needs_revision` advance to `shortlisted`. Top three per track are awarded `winner` status after physical prototype inspection.

## 4. Manufacturability Pre-Screening and Prototyping Liaison Workflow

To avoid selecting visually dramatic concepts that cannot be built on a real workshop floor, the competition integrates directly with the platform's YAML Manufacturability Engine (`app/craft_engine.py`):

1. Automated Pre-Screen at Intake (Day 0 of Submission): `POST /api/v1/competition/entries` automatically invokes `evaluate_manufacturability(track, specs)` for Track 1 and Track 2 entries, creating a linked `ManufacturabilityAssessment` record (`assessment_id`) and populating `manufacturability_verdict`.
2. Automated Triage Rules:
   - `manufacturable`: immediately cleared for blind jury scoring.
   - `needs_revision`: entrant receives itemized YAML violation notes and suggested modifications within 48 hours and gets one 5-day resubmission window before jury lock.
   - `not_manufacturable`: blocked from Module A commercial promotion (enforced with HTTP `409 Conflict` by `POST /api/v1/competition/entries/{entry_id}/promote`) unless redesigned and re-verified.
3. Physical Prototyping Liaison (Shortlisted Top 15 Entries, 10-Day Sprint):
   - An FDE Prototyping Liaison pairs each shortlisted designer with an anonymized pilot studio (`studio_gold_alpha` for jewelry, `workshop_hardwood_beta` for hardwood, or an accredited merch partner for Track 3).
   - Days 1 to 3: Master Artisan conducts Tier 2 CAD/joinery sign-off and freezes tooling parameters.
   - Days 4 to 8: Studio fabricates one physical proof-of-concept prototype (wax cast + bench finish for jewelry; CNC roughing + hand-chisel + slip-fit joinery test for hardwood).
   - Days 9 to 10: Prototype undergoes QC measurement against `MERCHANDISE_QUALITY_SPEC.md` and is photographed under standardized neutral lighting for final jury voting.

## 5. Global Distribution and Promotion Matrix

All public outreach runs on brand-neutral owned and community channels, coordinated with the Global Growth Stack (`/api/v1/growth/*`):

| Channel Category | Activation Format | Localization Languages | Compliance & Attribution Control |
| --- | --- | --- | --- |
| Multilingual Platform Storefront | Dedicated competition landing page, live entry gallery, collector pre-sale waitlist | EN, ZH, JA, ES | Auto-generated JSON-LD SEO schema and OpenGraph cards |
| Industrial Design and Craft Universities | Academic brief kit, studio webinar on YAML manufacturability tolerances, student mentorship hours | EN, ZH, JA | Zero commercial sponsor bias; open educational licensing |
| Open Maker and CAD Communities | Technical design challenge posts highlighting real goldsmith and mortise-and-tenon constraints | EN, ES, JA | Published sample tolerance sheets (`jewelry_rules.yaml`, `hardwood_rules.yaml`) |
| Digital Exhibition and Short-Drama Showcase | Interactive 2D/3D showcase paired with `Harbor of Craft` pilot reel (`sample_reel.mp4`) | Bilingual EN/ZH subtitles | Visible `AI-ASSISTED SYNTHETIC REEL` badge and public-heritage footer |
| Cross-Border Buyer Previews | Curated digital lookbook routed to qualified CRM wholesale accounts (`sample_crm_accounts`) | EN, JA, ES | Anonymized lead capture linking directly to Global Growth CRM tasks |

## 6. Commercial Handoff of Winning Works into Module A (C2M Pre-Sale)

Winning and shortlisted entries transition smoothly from award recognition into revenue-generating limited-edition manufacturing without manual re-entry:

1. Commercial Agreement Execution: Winner signs the standard `artist_factory_collab` addendum (or `LICENSING_CONTRACT_TEMPLATE.md` for Track 3 IP merchandise) locking edition cap (for example, `50` or `500` numbered units), retail unit price in integer cents, and revenue split.
2. One-Click Module A Promotion: Operations admin invokes `POST /api/v1/competition/entries/{entry_id}/promote` specifying `unit_price_cents`, `edition_limit`, and initial anchor order parameters.
3. Automated Platform Provisioning:
   - Entry status transitions to `promoted_to_presale` and binds `promoted_order_id`.
   - Module A (`order_engine.py`) creates an `artist_factory_collab` C2M order complete with sequential `edition_serial` (for example, `001/050`), immutable `collector_archive_hash`, and automated integer-cent split schedule.
   - Order enters the standard C2M state machine (`ordered -> work_order -> dispatched -> qc_passed -> shipped -> settled`) with full refund/dispute protection and collector provenance certificate generation.
4. Post-Launch Storefront Listing: Winning editions publish directly to the EN/ZH/JA/ES storefront with inquiry-to-CRM tracking for international boutique buyers.

## 7. Master 14-Week Competition Schedule and Risk Controls

| Milestone Window | Operational Activities | Owner |
| --- | --- | --- |
| Weeks 1 to 2 | Publish official multilingual brief, open `/api/v1/competition/entries`, host manufacturability Q&A | Competition Secretariat + FDE Lead |
| Weeks 3 to 7 | Open global submission window with rolling automated YAML pre-screening and 5-day revision loop | Automated Craft Engine + Master Artisans |
| Weeks 8 to 9 | Blind Round 1 jury evaluation; lock Top 15 shortlisted entries (`status = shortlisted`) | 7-Member Track Juries |
| Weeks 10 to 11 | Physical Golden Sample prototyping sprint at pilot studios and QC tolerance inspection | Prototyping Liaison + Pilot Studios |
| Week 12 | Final Round 2 prototype review, winner selection (`status = winner`), compliance and plagiarism audit | Jury Chair + IP Compliance Desk |
| Weeks 13 to 14 | One-click promotion into Module A limited-edition pre-sale (`promote`), multilingual collector drop launch | Merchandising + Global Growth Team |

### Key Operational Risk Mitigations

- Plagiarism or Unlicensed Motif Submission: run reverse visual check and mandatory `authorization_source` attestation prior to finalizing awards; withhold prize payout if an entrant cannot produce native layered CAD/vector working files.
- Prototype Schedule Slippage: reserve dedicated wax-printer and CNC contingency slots during Weeks 10 and 11 at two independent pilot studios per track.
- Bullion Price Volatility (Track 1): lock spot gold reference bands for 14-day pre-sale windows and disclose `+/- 3%` finished gram weight tolerance transparently on the checkout page.
