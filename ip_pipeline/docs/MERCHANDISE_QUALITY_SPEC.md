# Merchandise Derivative Licensing and Quality Control Specification

Document Version: 1.0.0
Applicable IP: Harbor of Craft (匠海守望) / Mingwang (明望) and Qingwen (清闻)
Companion Documents: `CHARACTER_DESIGN_MANUAL.md`, `LICENSING_CONTRACT_TEMPLATE.md`

## 1. Purpose, Inspection Baseline, and Heritage Notice

This specification defines binding physical tolerances, material compliance rules, safety test standards, and inspection gates for four commercial derivative product lines licensed from the Harbor of Craft character library.

Public Cultural Heritage Notice: Only the original studio-created character illustrations, prop geometries, and product drawings listed in `ip_pipeline/assets/asset_manifest.json` are subject to licensing control. Traditional maritime folklore prototypes and religious site names remain public heritage and are never claimed as exclusive IP. Every retail unit must display this non-exclusivity notice on its hangtag, inner card, or outer box.

### 1.1 Standard Batch Sampling Plan (ANSI/ASQ Z1.4, General Inspection Level II)

| Defect Severity | Acceptance Quality Limit (AQL) | Examples of Non-Conformance |
| --- | --- | --- |
| Critical | `0.0` (zero tolerance) | Sharp protruding metal burrs, toxic heavy-metal failure, incorrect precious-metal fineness, missing mandatory heritage notice, duplicate edition serial number |
| Major | `1.0` | Cold-enamel pinhole or chip, misaligned filigree border, wood split or loose brass inlay, color deviation Delta-E > 2.5, faulty clasp or broken stitching |
| Minor | `2.5` | Light micro-scratch visible only under 10x loupe on back bezel, minor gift-box crease under 3 mm, slight natural timber grain variation within Golden Sample range |

## 2. Product Line 1: Gold and Silver Jewelry Pendants (`HC-JW-*`)

Reference Design Sheet: `ip_pipeline/assets/merch_pendant_concept.svg` (`IP-MERCH-01`, Reversible Guardian Medallion Pendant).

### 2.1 Approved Materials and Fineness

| Edition Tier | Metal Specification | Assay Tolerance | Manufacturing Process |
| --- | --- | --- | --- |
| Collector Pure Gold | Au999 (`>= 99.9%` gold) | Zero negative tolerance per GB 11887 | Hard-gold electroforming or CNC precision stamping |
| Retail 18K Gold | Au750 (`>= 75.0%` gold) | Zero negative tolerance per ISO 9202 / GB 11887 | Lost-wax vacuum casting with CNC master wax |
| Accessible Silver | Ag925 (`>= 92.5%` sterling silver) | Zero negative tolerance; rhodium or palladium anti-tarnish plate (`>= 0.15 um`) | Lost-wax casting plus barrel and hand buffing |

### 2.2 Dimensional and Structural Tolerances

| Parameter | Nominal Spec (`HC-JW-01`) | Allowable Tolerance / Limit | Inspection Method |
| --- | --- | --- | --- |
| Medallion Outer Diameter | `28.0 mm` | `+/- 0.15 mm` | Digital Vernier caliper |
| Outer Bezel Thickness | `2.4 mm` | `+/- 0.12 mm` | Micrometer |
| Minimum Raised Filigree Wall Width | `>= 0.65 mm` | Strictly `>= 0.65 mm` (prevents casting shrinkage voids) | Optical profile projector |
| Cold-Enamel Recess Depth | `0.40 mm` | `0.35 mm to 0.50 mm` | Depth gauge before filling |
| Cold-Enamel Surface Flushness | Flush with bezel | `+/- 0.08 mm` meniscus, zero air bubbles at 10x loupe | 10x jewelers loupe |
| Bail Inner Aperture | `5.2 mm x 3.4 mm` | `+/- 0.15 mm` | Pin gauge |
| Jump-Ring Solder Tensile Strength | `>= 25 N` | Zero crack or elongation under 25 N pull for 10 seconds | Destructive lot test (1 pc per 200 pcs) |
| Unit Weight (18K / Au999 / Ag925) | `6.8 g / 8.2 g / 5.4 g` | `+/- 0.20 g` (18K/Ag), `+/- 0.25 g` (Au999) | Calibrated 0.01 g jewelry scale |

### 2.3 Safety, Chemical, and Serialization Gates

- Nickel release must stay below `0.5 ug/cm2/week` per EN 1811; total lead `< 100 ppm` and cadmium `< 75 ppm` per GB 28480 and REACH Annex XVII.
- Cold enamel curing must pass 24-hour artificial sweat immersion (ISO 3160-2) with zero blistering or color bleed.
- Every medallion carries laser-engraved alloy fineness mark (`Au999`, `Au750`, or `S925`), studio mark, and sequential serial (`001/500`) matched to an enclosed printed provenance card.

## 3. Product Line 2: Footwear and Apparel Collaborations (`HC-FA-*`)

Covers woven graphic hoodies, embroidered coastal overshirts, jacquard knitwear, and canvas or knit-upper casual footwear bearing Mingwang's lantern compass motif or Qingwen's acoustic wave graphics.

### 3.1 Graphic Reproduction and Color Controls

| Parameter | Standard Requirement | Test Protocol |
| --- | --- | --- |
| Palette Color Match | Delta-E (CIE2000) `<= 2.0` against Golden Sample swatch under D65 and TL84 light | Spectrophotometer measurement |
| Embroidery Stitch Density | Minimum `0.40 mm` satin spacing; zero puckering around circular compass or spiral arcs | Visual inspection on flat table |
| Screen / DTG Print Alignment | Multi-color registration offset `<= 0.5 mm` | Optical loupe check |
| Woven Motif Minimum Line | `>= 0.8 mm` for embroidered lines; `>= 0.4 mm` for heat-transfer or screen prints | Caliper check on strike-off |

### 3.2 Physical Durability and Chemical Compliance

- Colorfastness to washing (ISO 105-C06, 40 C): color change `>= Grade 4`, staining `>= Grade 4`.
- Colorfastness to rubbing (ISO 105-X12): dry rub `>= Grade 4`, wet rub `>= Grade 3-4` (including dark `#0E4D64` teal and `#1E5F52` jade dyes).
- Seam slippage and stitch density: minimum 11 to 13 stitches per inch (SPI) on structural garment seams; zero open seams or untrimmed thread tails over `3 mm`.
- Footwear bonding and flex: outsole-to-upper peel strength `>= 3.5 N/mm` (toe and heel zones `>= 4.0 N/mm`); 40,000 flex cycles at 45 degrees (SATRA TM92) with crack propagation `<= 2.0 mm`.
- Textile chemical safety: full compliance with GB 18401 Class B (direct skin contact) and OEKO-TEX Standard 100 limits for pH (`4.0 to 7.5`), formaldehyde (`<= 75 mg/kg`), banned AZO aromatic amines (not detected), and phthalates (`< 0.1%` in footwear PVC/PU prints).

## 4. Product Line 3: Hardwood-Carved Collectibles (`HC-WD-*`)

Reference Design Sheet: `ip_pipeline/assets/merch_woodcarving_concept.svg` (`IP-MERCH-02`, Paired Hardwood Guardian Figurines on Interlocking Wave Plinth).

### 4.1 Timber Sourcing and Seasoning

- Collector Grade: legally sourced, CITES-documented Burmese Padauk or Rosewood heartwood with chain-of-custody lot certificate attached to Gate 2 submission.
- Standard Grade: FSC-certified North American Black Walnut or kiln-dried coastal camphor hardwood.
- Kiln-dried equilibrium moisture content (EMC) at final QC and packing: strictly `8.0% to 11.0%` verified with a pinless inductive moisture meter across 10% of every batch (never ship green timber above 12% EMC).

### 4.2 Carving Geometry, Joinery, and Inlay Tolerances

| Parameter | Nominal Spec (`HC-WD-02`) | Allowable Tolerance / Limit | Structural Rationale |
| --- | --- | --- | --- |
| Figurine Height (Mingwang / Qingwen) | `180 mm / 172 mm` | `+/- 1.5 mm` | Balanced pair display alignment |
| Interlocking Plinth Footprint | `240 mm x 85 mm x 28 mm` | `+/- 0.8 mm` overall | Matches gift-box EVA foam cavity |
| Grain Direction | Vertical along torso axis | Within `+/- 8 degrees` of vertical | Prevents cross-grain shear fracture at cloak or sleeve tips |
| Minimum Carved Wall / Rib Thickness | `>= 4.0 mm` | Strictly `>= 4.0 mm` | Prevents chipping during hand-chiseling and courier transit |
| Maximum Unsupported Overhang | `<= 18.0 mm` | Strictly `<= 18.0 mm` | Lantern and sleeve ribbons must brace into body or plinth |
| Dovetail Plinth Interlock Fit | Slip-fit mortise and tenon | `+/- 0.12 mm` clearance | Hand-assemblable without hammering; zero wobble when seated |
| H62 Satin Brass Inlay Pin Depth | `>= 3.0 mm` | Flush sanded within `+/- 0.10 mm` | Prevents inlay pop-out across seasonal humidity swings |

### 4.3 Finishing and Climate Stability

- Sand progressively up to 1000-grit across all visible carved planes; zero CNC ball-nose step marks allowed on faces or robe folds.
- Finish with three (3) coats of zero-VOC natural tung oil and pure beeswax, hand-buffed to an even satin sheen (60-degree gloss reading `18 to 28 GU`). Heavy polyurethane plastic coatings are prohibited.
- Environmental chamber qualification (Gate 2 and every 500 units): expose two (2) completed sets to alternating 24 hours at `35% RH / 28 C` and 24 hours at `75% RH / 28 C`. Zero structural cracks, zero brass inlay separation, and plinth dovetail must remain operable.

## 5. Product Line 4: Cultural-Creative Gifts and Stationery (`HC-CG-*`)

Covers cloisonne lapel pins, glazed porcelain harbor mugs, laser-cut paper dawn lanterns, silk-blend pocket scarves, and hardcover artisan notebooks.

| Sub-Category | Key Technical and Safety Tolerance |
| --- | --- |
| Cloisonne / Hard-Enamel Pins | Zinc-alloy or brass base `>= 1.8 mm` thick; butterfly or rubber clutch pull retention `>= 15 N`; crisp raised metal walls `>= 0.25 mm`; smooth flat enamel polish with zero overflow |
| Glazed Ceramic Mugs and Tea Vessels | Lead and cadmium leaching well below FDA CPG 7117.06 and GB 4806.4 limits; thermal shock survival from `120 C` to `20 C` water without crazing; microwave-safe unless gold decal is explicitly marked hand-wash only |
| Paper Lanterns and Stationery | FSC paper stock `>= 250 gsm` for structural folding lanterns; soy-based archival inks; clean die-cut crease lines with zero fiber tearing |
| Silk-Blend Coastal Scarves | Hand-rolled or fine baby-hem edge stitch `>= 14 SPI`; exact `#0E4D64` / `#1E5F52` / `#D4A359` color match (`Delta-E <= 2.0`); care label compliant with ISO 3758 |

## 6. Packaging, Drop Testing, and CAPA Protocol

- Protective Packaging: jewelry ships in anti-tarnish lined rigid presentation boxes; hardwood figurines ship inside dual-density custom-cut EVA foam cradles inside double-wall corrugated cartons.
- Transit Verification: packaged retail units must pass ISTA 1A (ten-drop sequence from 760 mm for cartons under 9.5 kg) with zero damage to product or collector presentation box.
- Corrective and Preventive Action (CAPA): any batch failing AQL inspection is quarantined immediately. Licensee must submit a root-cause report and reworked sample within seven (7) business days before resuming shipment. Three consecutive batch rejections in any twelve-month window constitute material breach under Article 8.2 of the Licensing Agreement.
