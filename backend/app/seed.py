"""Deterministic, 100% synthetic anonymized seed data for first-run platform startup."""

from __future__ import annotations

import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config_loader import load_licensing_policy
from app.craft_engine import evaluate_manufacturability
from app.models import (
    CompetitionEntry,
    CrmLead,
    CulturalPattern,
    DesignConcept,
    ManufacturabilityAssessment,
    Order,
    utcnow,
)
from app.order_engine import create_c2m_order, transition_order_status
from app.svg_studio import generate_concept_svg, generate_pattern_svg


def seed_initial_data(db: Session) -> None:
    """Populate deterministic synthetic demo records when database tables are empty."""
    existing_patterns = db.scalar(select(func.count(CulturalPattern.id))) or 0
    if existing_patterns > 0:
        return

    policy = load_licensing_policy()
    folklore_disclaimer = policy.get("folklore_disclaimer", "")

    # 1. Seed 8 verified cultural patterns across all 3 clusters
    pattern_defs = [
        {
            "code": "PAT-COAST-001",
            "name": "East-Sea Cresting Wave Filigree",
            "name_zh": "东海叠浪花丝纹",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["wave", "maritime", "filigree", "sea"],
            "colors": ["#D4AF37", "#1B3B4B", "#C79A5B", "#F6E7C1"],
            "style_description": "Layered coastal wave arcs calibrated for 0.85 mm filigree bridges and chased gold relief.",
            "authorization_source": "public_domain_folklore",
            "usage_scope": "commercial_c2m_jewelry",
            "provenance_note": "Synthesized from public-domain coastal heritage woodblock archives (19th c.).",
        },
        {
            "code": "PAT-COAST-002",
            "name": "Maritime Beacon Lantern Medallion",
            "name_zh": "海灯引航团花纹",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["lantern", "beacon", "guardian", "medallion"],
            "colors": ["#C89B3C", "#7C2D12", "#1E4E5F", "#FDF6E3"],
            "style_description": "Octagonal harbor beacon geometry suited for signet chasing and pendant cutouts.",
            "authorization_source": "original_commissioned_work",
            "usage_scope": "cultural_ip_derivative",
            "provenance_note": "Original derivative commissioned for platform coastal craft showcase.",
        },
        {
            "code": "PAT-COAST-003",
            "name": "Auspicious Sea-Cloud Ruyi Scroll",
            "name_zh": "海云如意卷草纹",
            "industry_cluster": "hardwood_furniture",
            "motif_tags": ["cloud", "scroll", "ruyi", "classical"],
            "colors": ["#6E3219", "#3B1A0D", "#C79A5B", "#EAE0D0"],
            "style_description": "Longitudinal grain-aligned cloud scroll designed for Ming-style tea table aprons.",
            "authorization_source": "municipal_archive_open_license",
            "usage_scope": "commercial_c2m_furniture",
            "provenance_note": "Open heritage digital rubbing adapted for 3-axis CNC roughing and hand carving.",
        },
        {
            "code": "PAT-COAST-004",
            "name": "Scholar Window Key-Fret Lattice",
            "name_zh": "文人回字冰裂格栅",
            "industry_cluster": "hardwood_furniture",
            "motif_tags": ["lattice", "fretwork", "geometric", "ming"],
            "colors": ["#5A2712", "#2C1208", "#B68646", "#EFE7DA"],
            "style_description": "Interlocking geometric lattice with mortise-safe rail widths for display cabinets.",
            "authorization_source": "artisan_guild_authorized",
            "usage_scope": "commercial_c2m_furniture",
            "provenance_note": "Authorized by Anonymized Southern Classical Joinery Guild.",
        },
        {
            "code": "PAT-COAST-005",
            "name": "Twin-Guardian Compass Rose Emblem",
            "name_zh": "双护航罗盘纹",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["guardian", "compass", "maritime", "relief"],
            "colors": ["#D4AF37", "#143A4A", "#A83B24", "#FAF2DC"],
            "style_description": "Original compass emblem inspired by Far-Sighted & Far-Hearing maritime legends.",
            "authorization_source": "original_commissioned_work",
            "usage_scope": "global_cross_border_merchandise",
            "provenance_note": "Platform original visual emblem carrying explicit non-exclusive folklore disclaimer.",
        },
        {
            "code": "PAT-COAST-006",
            "name": "Tide-Weave Jacquard Geometric Band",
            "name_zh": "潮汐织锦几何纹",
            "industry_cluster": "footwear_apparel",
            "motif_tags": ["wave", "geometric", "jacquard", "knit"],
            "colors": ["#1B5E63", "#D95D39", "#F3EDE2", "#202A36"],
            "style_description": "Seamless repeating jacquard knit stripe engineered for digital flat-knit sneaker uppers.",
            "authorization_source": "creative_commons_by_sa",
            "usage_scope": "commercial_c2m_apparel",
            "provenance_note": "Open CC BY-SA 4.0 textile motif adapted for 4-yarn knit programming.",
        },
        {
            "code": "PAT-COAST-007",
            "name": "Harbor Pine & Crane Relief Panel",
            "name_zh": "海松仙鹤浮雕纹",
            "industry_cluster": "hardwood_furniture",
            "motif_tags": ["pine", "relief", "scroll", "heritage"],
            "colors": ["#6B3A22", "#341B0E", "#C9A15C", "#F2E9DB"],
            "style_description": "Shallow 7 mm longitudinal relief motif crafted for rosewood scholar chair splats.",
            "authorization_source": "public_domain_folklore",
            "usage_scope": "commercial_c2m_furniture",
            "provenance_note": "Traditional coastal architectural motif in public domain.",
        },
        {
            "code": "PAT-COAST-008",
            "name": "Coral Reef Granulation Border",
            "name_zh": "珊瑚珠粒边饰纹",
            "industry_cluster": "gold_jewelry",
            "motif_tags": ["coral", "sea", "granulation", "border"],
            "colors": ["#D4AF37", "#B84A39", "#1B3B4B", "#FAF1DC"],
            "style_description": "Beaded gold granulation edge motif calibrated for 0.30 mm wax-printer detail safety.",
            "authorization_source": "artisan_guild_authorized",
            "usage_scope": "commercial_c2m_jewelry",
            "provenance_note": "Authorized guild border pattern for heirloom bangles and pendants.",
        },
    ]

    patterns: list[CulturalPattern] = []
    for item in pattern_defs:
        p = CulturalPattern(
            code=item["code"],
            name=item["name"],
            name_zh=item["name_zh"],
            industry_cluster=item["industry_cluster"],
            motif_tags_json=json.dumps(item["motif_tags"]),
            colors_json=json.dumps(item["colors"]),
            style_description=item["style_description"],
            svg_preview=generate_pattern_svg(
                item["name"], item["motif_tags"], item["colors"], item["industry_cluster"]
            ),
            authorization_source=item["authorization_source"],
            usage_scope=item["usage_scope"],
            provenance_note=item["provenance_note"],
            folklore_disclaimer=folklore_disclaimer,
            license_verified=True,
        )
        db.add(p)
        patterns.append(p)
    db.flush()

    # 2. Seed 3 initial Design Concepts
    concept_defs = [
        {
            "code": "CON-2026-001",
            "title": "Sea-Wave Filigree 18K Gold Pendant",
            "industry_cluster": "gold_jewelry",
            "prompt": "Openwork coastal wave medallion in satin 18K gold with sapphire droplet accent.",
            "base_form": "pendant",
            "material": "18k_gold",
            "pattern": patterns[0],
            "palette": ["#D4AF37", "#8B6914", "#1B3B4B", "#F6E7C1"],
            "variants": [
                {"material": "18k_gold", "finish": "satin_brushed", "est_weight_g": 6.4},
                {"material": "24k_gold", "finish": "ancient_matte", "est_weight_g": 8.1},
                {"material": "925_silver", "finish": "oxidized_relief", "est_weight_g": 4.9},
            ],
            "series": [
                {"item": "Matching Wave Drop Earrings", "base_form": "earrings"},
                {"item": "Tidal Crest Signet Ring", "base_form": "ring"},
                {"item": "Openwork Wave Cuff Bangle", "base_form": "bangle"},
            ],
        },
        {
            "code": "CON-2026-002",
            "title": "Ming-Style Coastal Cloud Tea Table",
            "industry_cluster": "hardwood_furniture",
            "prompt": "Low-profile classical hardwood tea table with cloud-scroll apron and mortise-and-tenon joinery.",
            "base_form": "tea_table",
            "material": "seasoned_rosewood",
            "pattern": patterns[2],
            "palette": ["#6E3219", "#3B1A0D", "#C79A5B", "#EAE0D0"],
            "variants": [
                {"material": "seasoned_rosewood", "finish": "natural_raw_lacquer", "emc_pct": 10.2},
                {"material": "burmese_padauk", "finish": "tung_oil_wax", "emc_pct": 9.8},
                {"material": "black_walnut", "finish": "shellac_barrier", "emc_pct": 10.0},
            ],
            "series": [
                {"item": "Cloud-Scroll Tea Stool (Pair)", "base_form": "chair"},
                {"item": "Lattice Tea Caddy Cabinet", "base_form": "cabinet"},
                {"item": "Carved Incense Side Stand", "base_form": "console"},
            ],
        },
        {
            "code": "CON-2026-003",
            "title": "Twin-Guardian Compass Heritage Signet Ring",
            "industry_cluster": "gold_jewelry",
            "prompt": "Heavy 24K matte signet engraved with original maritime compass emblem.",
            "base_form": "ring",
            "material": "24k_gold",
            "pattern": patterns[4],
            "palette": ["#D4AF37", "#143A4A", "#A83B24", "#FAF2DC"],
            "variants": [
                {"material": "24k_gold", "finish": "hammered_matte", "est_weight_g": 11.2},
                {"material": "18k_gold", "finish": "mirror_bevel", "est_weight_g": 9.4},
            ],
            "series": [
                {"item": "Compass Medallion Pendant", "base_form": "pendant"},
                {"item": "Navigator Cufflinks", "base_form": "cufflinks"},
            ],
        },
    ]

    concepts: list[DesignConcept] = []
    for c in concept_defs:
        obj = DesignConcept(
            concept_code=c["code"],
            title=c["title"],
            industry_cluster=c["industry_cluster"],
            prompt=c["prompt"],
            base_form=c["base_form"],
            material=c["material"],
            reference_style="coastal_heritage",
            pattern_id=c["pattern"].id,
            palette_json=json.dumps(c["palette"]),
            material_variants_json=json.dumps(c["variants"]),
            series_expansion_json=json.dumps(c["series"]),
            svg_preview=generate_concept_svg(
                c["title"],
                c["industry_cluster"],
                c["base_form"],
                c["material"],
                c["palette"],
                pattern_name=c["pattern"].name,
            ),
        )
        db.add(obj)
        concepts.append(obj)
    db.flush()

    # 3. Seed 2 initial Manufacturability Assessments (1 artisan_confirmed, 1 ai_preliminary)
    jwl_specs = {
        "alloy": "18k_gold",
        "wall_thickness_mm": 1.10,
        "stone_carat": 0.40,
        "prong_count": 4,
        "undercut_angle_deg": 32.0,
        "filigree_span_mm": 6.5,
        "hallmark_area_mm2": 6.0,
        "chasing_relief_depth_mm": 0.40,
        "min_feature_mm": 0.25,
        "max_dimension_mm": 38.0,
        "requires_laser_welding": True,
    }
    res1 = evaluate_manufacturability("gold_jewelry", jwl_specs, "studio_gold_alpha")
    db.add(
        ManufacturabilityAssessment(
            concept_id=concepts[0].id,
            concept_name=concepts[0].title,
            industry_cluster="gold_jewelry",
            studio_id=res1["studio_id"],
            input_specs_json=json.dumps(jwl_specs),
            verdict=res1["verdict"],
            review_stage="artisan_confirmed",
            violations_json=json.dumps(res1["violations"]),
            modifications_json=json.dumps(res1["modifications"]),
            equipment_checks_json=json.dumps(res1["equipment_checks"]),
            artisan_reviewer="Master Lin (Anonymized Goldsmith)",
            artisan_verdict="manufacturable",
            artisan_notes="Verified 1.1 mm gallery wall and 6.5 mm wave filigree spans; approved for wax treeing.",
            reviewed_at=utcnow(),
        )
    )

    hwd_specs = {
        "tenon_depth_ratio": 0.42,
        "moisture_content_pct": 10.8,
        "overhang_cantilever_ratio": 0.16,
        "cross_grain_carving": False,
        "carving_relief_depth_mm": 10.0,
        "kiln_dried": True,
        "timber_oil_content": "high",
        "finish_type": "water_based_poly",
        "required_cnc_axes": 3,
        "hand_carving_fallback": True,
        "max_component_length_mm": 1120.0,
    }
    res2 = evaluate_manufacturability("hardwood_furniture", hwd_specs, "workshop_hardwood_beta")
    db.add(
        ManufacturabilityAssessment(
            concept_id=concepts[1].id,
            concept_name="Carved Wave-Crest Scholar Chair (Draft)",
            industry_cluster="hardwood_furniture",
            studio_id=res2["studio_id"],
            input_specs_json=json.dumps(hwd_specs),
            verdict=res2["verdict"],
            review_stage="ai_preliminary",
            violations_json=json.dumps(res2["violations"]),
            modifications_json=json.dumps(res2["modifications"]),
            equipment_checks_json=json.dumps(res2["equipment_checks"]),
        )
    )

    # 4. Seed 3 Orders spanning all 3 co-creation models
    ord1 = create_c2m_order(
        db,
        co_creation_model="designer_presale",
        concept_title=concepts[0].title,
        industry_cluster="gold_jewelry",
        buyer_alias="Pacific Meridian Boutique (Synthetic)",
        designer_alias="Designer Aria Chen (Synthetic)",
        concept_id=concepts[0].id,
        unit_price_cents=48000,
        quantity=2,
    )
    for st in ("work_order", "dispatched", "qc_passed", "shipped", "settled"):
        transition_order_status(db, ord1, st, actor="seed_pipeline", notes=f"Seed lifecycle step: {st}")

    ord2 = create_c2m_order(
        db,
        co_creation_model="consumer_custom",
        concept_title=concepts[1].title,
        industry_cluster="hardwood_furniture",
        buyer_alias="Kyoto Tea Pavilion Interiors (Synthetic)",
        designer_alias="Studio Sunmao (Synthetic)",
        concept_id=concepts[1].id,
        unit_price_cents=285000,
        quantity=1,
    )
    transition_order_status(db, ord2, "work_order", actor="seed_pipeline", notes="Kiln timber lot allocated.")
    transition_order_status(db, ord2, "dispatched", actor="seed_pipeline", notes="Dispatched to Southern Timber Workshop.")

    ord3 = create_c2m_order(
        db,
        co_creation_model="artist_factory_collab",
        concept_title=concepts[2].title,
        industry_cluster="gold_jewelry",
        buyer_alias="Collector Vault #07 (Synthetic)",
        designer_alias="Master Artisan & Artist Duo (Synthetic)",
        concept_id=concepts[2].id,
        unit_price_cents=125000,
        quantity=1,
        edition_limit=50,
    )
    for st in ("work_order", "dispatched", "qc_passed"):
        transition_order_status(db, ord3, st, actor="seed_pipeline", notes=f"Collector edition {st}")

    # 5. Seed 2 synthetic cross-border CRM Leads
    db.add_all(
        [
            CrmLead(
                lead_code="LEAD-2026-0001",
                buyer_alias="Kenji Takahashi (Synthetic)",
                company_alias="Kuroshio Fine Accessories KK (Synthetic)",
                country="Japan",
                language="ja",
                industry_cluster="gold_jewelry",
                inquiry_text="Requesting 18K coastal wave filigree pendant samples, MOQ 20 units, EN 1811 nickel-free assay report.",
                estimated_order_cents=960000,
                intent_score=88,
                intent_tier="high",
                status="followup_scheduled",
                assigned_agent="Aurelia Craft Ops Agent",
                followup_task_json=json.dumps(
                    {
                        "channel": "email",
                        "language": "ja",
                        "due_hours": 4,
                        "action": "Send Japanese 18K filigree sample catalog, XRF assay template, and 5-day wax quote.",
                    }
                ),
                followup_history_json=json.dumps([]),
            ),
            CrmLead(
                lead_code="LEAD-2026-0002",
                buyer_alias="Elena Morales (Synthetic)",
                company_alias="Casa Madera Design Studio (Synthetic)",
                country="Spain",
                language="es",
                industry_cluster="hardwood_furniture",
                inquiry_text="Bespoke Ming-style tea tables for boutique hotel lounge in Madrid; need ISPM-15 export crate specs.",
                estimated_order_cents=2400000,
                intent_score=91,
                intent_tier="high",
                status="contacted",
                assigned_agent="Sunmao Timber Ops Agent",
                followup_task_json=json.dumps(
                    {
                        "channel": "email",
                        "language": "es",
                        "due_hours": 6,
                        "action": "Share Spanish timber EMC moisture sheet, raw lacquer swatches, and CIF Madrid crating quote.",
                    }
                ),
                followup_history_json=json.dumps(
                    [
                        {
                            "timestamp": utcnow().isoformat(),
                            "action_taken": "Sent Spanish technical dossier and kiln EMC certificate.",
                            "channel": "email",
                            "status": "contacted",
                        }
                    ]
                ),
            ),
        ]
    )

    # 6. Seed 3 Global Design Competition Entries
    db.add_all(
        [
            CompetitionEntry(
                entry_code="CMP-2026-001",
                track="gold_jewelry",
                title="Tidal Lantern Reversible Gold Charm",
                designer_alias="Sora Lindqvist (Synthetic)",
                country="Sweden",
                concept_summary="Reversible 18K maritime lantern charm with 1.05 mm wall and 5.5 mm filigree windows.",
                specs_json=json.dumps(jwl_specs),
                manufacturability_verdict="manufacturable",
                judge_score=93.5,
                judge_notes="Strong cultural clarity and clean lost-wax proportions.",
                status="winner",
            ),
            CompetitionEntry(
                entry_code="CMP-2026-002",
                track="hardwood_furniture",
                title="Floating Harbor Tea Caddy Table",
                designer_alias="Min-Jae Park (Synthetic)",
                country="South Korea",
                concept_summary="Compact mortise-and-tenon tea table integrating lattice tray inserts.",
                specs_json=json.dumps(
                    {
                        "tenon_depth_ratio": 0.64,
                        "moisture_content_pct": 10.0,
                        "overhang_cantilever_ratio": 0.16,
                        "cross_grain_carving": False,
                        "carving_relief_depth_mm": 7.0,
                        "kiln_dried": True,
                        "timber_oil_content": "high",
                        "finish_type": "natural_raw_lacquer",
                        "required_cnc_axes": 3,
                        "hand_carving_fallback": True,
                        "max_component_length_mm": 1400.0,
                    }
                ),
                manufacturability_verdict="manufacturable",
                judge_score=89.0,
                judge_notes="Excellent joinery stability and hospitality appeal.",
                status="shortlisted",
            ),
            CompetitionEntry(
                entry_code="CMP-2026-003",
                track="cultural_ip_merch",
                title="Mingwang & Qingwen Enamel Pin Twin Set",
                designer_alias="Mateo Silva (Synthetic)",
                country="Mexico",
                concept_summary="Collectible dual maritime guardian cloisonne pins paired with story booklet.",
                specs_json=json.dumps({}),
                manufacturability_verdict="manufacturable",
                judge_score=91.0,
                judge_notes="High cross-border gift appeal and faithful character silhouettes.",
                status="shortlisted",
            ),
        ]
    )

    db.commit()
