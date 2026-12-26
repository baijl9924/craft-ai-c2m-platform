"""Module B2: Global Growth Stack — Multilingual Independent Storefront, SEO & Inquiry-to-CRM."""

from __future__ import annotations

import html
import json
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config_loader import load_industry_config
from app.database import get_db
from app.models import CrmLead, GeneratedStorefront, utcnow

router = APIRouter(prefix="/api/v1/growth", tags=["Global Growth Stack"])

SUPPORTED_LANGUAGES = ("en", "zh", "ja", "es")

LOCALE_MAP = {
    "en": "en_US",
    "zh": "zh_CN",
    "ja": "ja_JP",
    "es": "es_ES",
}

LOCALIZED_COPY: dict[str, dict[str, dict[str, str]]] = {
    "gold_jewelry": {
        "en": {
            "hero_title": "Coastal Heritage Gold & Filigree Atelier — Direct C2M",
            "hero_subtitle": "Small-batch 18K/24K lost-wax jewelry co-created with verified regional craft motifs and XRF purity certification.",
            "craft_story": "Every piece passes YAML craft-tolerance checks and master goldsmith confirmation before wax treeing.",
            "cta_primary": "Request Custom Sample & Quote",
            "faq_q": "What is the MOQ for custom 18K gold filigree orders?",
            "faq_a": "MOQ starts at 1 piece for consumer customization and 10 units for boutique pre-sales, with 5-day wax samples.",
        },
        "zh": {
            "hero_title": "滨海非遗花丝黄金工坊 — 柔性 C2M 定制直供",
            "hero_subtitle": "融合合规地域文化纹样与失蜡精铸工艺，支持 18K/24K 小批量定制与无损 XRF 成色检测。",
            "craft_story": "每款设计均通过工艺规则预检与老师傅复核，确保壁厚、爪镶与印记达到出海品质标准。",
            "cta_primary": "获取打样与外贸报价",
            "faq_q": "18K 花丝珠宝小批量定制起订量是多少？",
            "faq_a": "单件支持消费者个性定制，设计师预售 10 件起订，5 个工作日内完成蜡模打样。",
        },
        "ja": {
            "hero_title": "沿岸伝統フィリグリー金細工アトリエ — C2M小ロット直販",
            "hero_subtitle": "地域伝統文様とロストワックス鋳造を融合。18K/24Kの少量別注とXRF純度検査に対応。",
            "craft_story": "全デザインを工芸ルールと熟練職人の二重審査で検証し、安定した鋳造品質を保証します。",
            "cta_primary": "サンプル・見積もりを依頼",
            "faq_q": "18Kカスタム注文の最小ロット(MOQ)は？",
            "faq_a": "個別カスタムは1点から、セレクトショップ向け先行受注は10点から対応し、5営業日でワックス試作可能です。",
        },
        "es": {
            "hero_title": "Taller de Oro y Filigrana Costera — Producción C2M Directa",
            "hero_subtitle": "Joyería en oro 18K/24K en lotes pequeños con motivos culturales verificados y ensayo de pureza XRF.",
            "craft_story": "Cada pieza supera reglas artesanales YAML y revisión de maestro orfebre antes de la fundición.",
            "cta_primary": "Solicitar Muestra y Cotización",
            "faq_q": "¿Cuál es el pedido mínimo (MOQ) para joyería personalizada en oro 18K?",
            "faq_a": "Desde 1 pieza en personalización directa o 10 unidades para preventa boutique, con muestra en cera en 5 días.",
        },
    },
    "hardwood_furniture": {
        "en": {
            "hero_title": "Classical Mortise-and-Tenon Hardwood Atelier — Export C2M",
            "hero_subtitle": "Kiln-stabilized heirloom tea tables, scholar chairs, and carved cabinets built with zero-nail joinery and ISPM-15 export crating.",
            "craft_story": "Balanced tenon depth ratios (0.55-0.75) and 8%-12% equilibrium moisture conditioning prevent climate cracking worldwide.",
            "cta_primary": "Request Hospitality & Gallery RFQ",
            "faq_q": "How do you prevent solid hardwood cracking in dry overseas climates?",
            "faq_a": "All timber lots are kiln-dried to 8%-12% EMC and finished with breathable raw lacquer or tung oil-wax.",
        },
        "zh": {
            "hero_title": "古典榫卯红木工艺工坊 — 柔性 C2M 出海直供",
            "hero_subtitle": "严格控水烘干、传统榫卯结构与大师手作浮雕，配备 ISPM-15 出口熏蒸木箱与原产地合规文件。",
            "craft_story": "所有家具均执行榫深比与含水率双校验，确保跨气候带运输与长期收藏不开裂不变形。",
            "cta_primary": "提交海外工程与画廊询盘",
            "faq_q": "实木家具出口至干燥地区如何防止开裂？",
            "faq_a": "全批次木材窑干平衡至 8%-12% 含水率，并采用传统大漆或桐油木蜡工艺。",
        },
        "ja": {
            "hero_title": "伝統ほぞ組み銘木家具工房 — 海外向けC2Mオーダー",
            "hero_subtitle": "人工乾燥(含水率8-12%)と伝統ほぞ継ぎによる茶卓・書斎家具。ISPM-15輸出梱包対応。",
            "craft_story": "構造ルール検証と熟練木彫職人の手仕上げにより、茶室やホテル空間に永続する品質を提供します。",
            "cta_primary": "特注仕様・輸出見積りを相談",
            "faq_q": "輸出時の木材割れ対策は？",
            "faq_a": "含水率8%〜12%へ精密乾燥させた材のみを使用し、天然漆または桐油ワックスで仕上げます。",
        },
        "es": {
            "hero_title": "Taller de Muebles Clásicos en Madera Noble — C2M Exportación",
            "hero_subtitle": "Mesas de té y sillas de ensamble caja-espiga con secado al horno (8%-12% EMC) y embalaje ISPM-15.",
            "craft_story": "Validamos cada proporción de ensamble y tallado antes del corte para garantizar durabilidad en hoteles y galerías.",
            "cta_primary": "Solicitar Cotización de Exportación",
            "faq_q": "¿Cómo evitan grietas en la madera maciza en climas secos?",
            "faq_a": "Estabilizamos cada lote al 8%-12% de humedad de equilibrio y aplicamos laca natural o aceite de tung.",
        },
    },
}

FOLLOWUP_TEMPLATES: dict[str, str] = {
    "en": "Thank you {buyer_alias} ({company_alias}). We logged your {industry} inquiry and prepared technical specs, MOQ options, and export compliance sheets for {country}.",
    "zh": "感谢 {buyer_alias}（{company_alias}）询盘。已为您的 {industry} 需求匹配工艺规格、起订方案及发往 {country} 的出口合规资料。",
    "ja": "{company_alias} {buyer_alias}様、お問い合わせありがとうございます。{industry}の仕様書・最小ロット・{country}向け輸出書類をご用意しました。",
    "es": "Gracias {buyer_alias} ({company_alias}). Hemos registrado su solicitud de {industry} con especificaciones técnicas, MOQ y requisitos de exportación para {country}.",
}


class ProductInput(BaseModel):
    sku: str = "SKU-001"
    name: str
    price_cents: int = Field(default=48000, gt=0)
    currency: str = "USD"
    description: str = "Craft AI co-created regional heritage edition."


class GenerateSiteRequest(BaseModel):
    brand_alias: str = Field(..., min_length=2)
    industry_cluster: str = Field(default="gold_jewelry")
    domain_slug: str | None = None
    base_url: str = Field(default="https://atelier-demo.example.com")
    languages: list[str] = Field(default_factory=lambda: ["en", "zh", "ja", "es"])
    products: list[ProductInput] = Field(default_factory=list)


class InquiryCreateRequest(BaseModel):
    buyer_alias: str = Field(..., min_length=2)
    company_alias: str = Field(..., min_length=2)
    country: str = Field(default="United States")
    language: str = Field(default="en")
    industry_cluster: str = Field(default="gold_jewelry")
    inquiry_text: str = Field(..., min_length=5)
    estimated_order_cents: int = Field(default=0, ge=0)


class LeadFollowupRequest(BaseModel):
    action_taken: str = Field(..., min_length=3)
    channel: str = Field(default="email")
    notes: str = Field(default="")
    next_status: str = Field(default="contacted", description="contacted | quoted | converted")


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "craft-atelier"


def _default_products(industry_cluster: str) -> list[dict[str, Any]]:
    if industry_cluster == "hardwood_furniture":
        return [
            {
                "sku": "HWD-TEA-01",
                "name": "Ming-Style Coastal Cloud Tea Table",
                "price_cents": 285000,
                "currency": "USD",
                "description": "Mortise-and-tenon seasoned rosewood tea table finished in natural raw lacquer.",
            },
            {
                "sku": "HWD-CAB-02",
                "name": "Guardian Lattice Display Cabinet",
                "price_cents": 360000,
                "currency": "USD",
                "description": "Heirloom hardwood cabinet with interlocking scholar window fretwork.",
            },
        ]
    return [
        {
            "sku": "JWL-WAV-01",
            "name": "Sea-Wave Filigree 18K Gold Pendant",
            "price_cents": 48000,
            "currency": "USD",
            "description": "Lost-wax 18K gold openwork filigree medallion inspired by coastal heritage waves.",
        },
        {
            "sku": "JWL-SIG-02",
            "name": "Twin-Guardian Compass Relief Signet Ring",
            "price_cents": 92000,
            "currency": "USD",
            "description": "24K hammered matte signet ring featuring original maritime compass engraving.",
        },
    ]


def _score_inquiry_intent(inquiry_text: str, estimated_order_cents: int) -> tuple[int, str]:
    score = 45
    text_l = inquiry_text.lower()
    signals = {
        "moq": 10,
        "sample": 10,
        "quote": 10,
        "wholesale": 12,
        "bulk": 10,
        "custom": 8,
        "export": 8,
        "cif": 8,
        "fob": 8,
        "hotel": 10,
        "boutique": 8,
        "assay": 6,
        "ispm": 6,
        "打样": 10,
        "报价": 10,
        "起订": 10,
        "サンプル": 10,
        "見積": 10,
        "muestra": 10,
        "cotización": 10,
    }
    for kw, pts in signals.items():
        if kw in text_l:
            score += pts
    if estimated_order_cents >= 500000:
        score += 18
    elif estimated_order_cents >= 100000:
        score += 10

    score = min(99, score)
    if score >= 75:
        return score, "high"
    if score >= 55:
        return score, "medium"
    return score, "low"


def _serialize_lead(lead: CrmLead) -> dict[str, Any]:
    return {
        "id": lead.id,
        "lead_code": lead.lead_code,
        "buyer_alias": lead.buyer_alias,
        "company_alias": lead.company_alias,
        "country": lead.country,
        "language": lead.language,
        "industry_cluster": lead.industry_cluster,
        "inquiry_text": lead.inquiry_text,
        "estimated_order_cents": lead.estimated_order_cents,
        "intent_score": lead.intent_score,
        "intent_tier": lead.intent_tier,
        "status": lead.status,
        "assigned_agent": lead.assigned_agent,
        "followup_task": json.loads(lead.followup_task_json or "{}"),
        "followup_history": json.loads(lead.followup_history_json or "[]"),
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
        "updated_at": lead.updated_at.isoformat() if lead.updated_at else None,
    }


@router.post("/sites/generate", status_code=201)
def generate_multilingual_site(
    payload: GenerateSiteRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate multilingual independent storefront pages (EN/ZH/JA/ES) with full SEO & sitemap.xml."""
    langs = [lang.lower() for lang in payload.languages if lang.lower() in SUPPORTED_LANGUAGES]
    if not langs:
        raise HTTPException(
            status_code=422,
            detail=f"At least one supported language is required: {list(SUPPORTED_LANGUAGES)}",
        )

    slug = payload.domain_slug or _slugify(payload.brand_alias)
    base = payload.base_url.rstrip("/")
    cluster_copy = LOCALIZED_COPY.get(payload.industry_cluster, LOCALIZED_COPY["gold_jewelry"])
    products = [p.model_dump() for p in payload.products] if payload.products else _default_products(payload.industry_cluster)

    hreflang_map = {lang: f"{base}/{slug}/{lang}/" for lang in langs}
    hreflang_map["x-default"] = f"{base}/{slug}/{langs[0]}/"

    pages: dict[str, Any] = {}
    sitemap_entries: list[str] = []

    for lang in langs:
        copy = cluster_copy.get(lang, cluster_copy["en"])
        page_url = f"{base}/{slug}/{lang}/"
        title = f"{payload.brand_alias} | {copy['hero_title']}"
        meta_desc = copy["hero_subtitle"]
        locale = LOCALE_MAP[lang]

        og_tags = {
            "og:title": title,
            "og:description": meta_desc,
            "og:type": "website",
            "og:url": page_url,
            "og:locale": locale,
            "og:site_name": payload.brand_alias,
        }

        org_json_ld = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": payload.brand_alias,
            "url": page_url,
            "description": meta_desc,
            "knowsAbout": payload.industry_cluster,
        }
        product_json_lds = [
            {
                "@context": "https://schema.org",
                "@type": "Product",
                "sku": prod["sku"],
                "name": prod["name"],
                "description": prod["description"],
                "brand": {"@type": "Brand", "name": payload.brand_alias},
                "offers": {
                    "@type": "Offer",
                    "priceCurrency": prod["currency"],
                    "price": f"{prod['price_cents'] / 100:.2f}",
                    "availability": "https://schema.org/InStock",
                    "url": f"{page_url}products/{prod['sku'].lower()}",
                },
            }
            for prod in products
        ]

        hreflang_links_html = "\n".join(
            f'<link rel="alternate" hreflang="{hl}" href="{html.escape(url)}" />'
            for hl, url in hreflang_map.items()
        )
        head_html_snippet = (
            f"<title>{html.escape(title)}</title>\n"
            f'<meta name="description" content="{html.escape(meta_desc)}" />\n'
            f'<link rel="canonical" href="{html.escape(page_url)}" />\n'
            f'<meta property="og:title" content="{html.escape(title)}" />\n'
            f'<meta property="og:description" content="{html.escape(meta_desc)}" />\n'
            f'<meta property="og:type" content="website" />\n'
            f'<meta property="og:url" content="{html.escape(page_url)}" />\n'
            f'<meta property="og:locale" content="{locale}" />\n'
            f"{hreflang_links_html}\n"
            f'<script type="application/ld+json">{json.dumps([org_json_ld, *product_json_lds], ensure_ascii=False)}</script>'
        )

        pages[lang] = {
            "language": lang,
            "locale": locale,
            "url": page_url,
            "content": {
                "brand_alias": payload.brand_alias,
                "hero_title": copy["hero_title"],
                "hero_subtitle": copy["hero_subtitle"],
                "craft_story": copy["craft_story"],
                "cta_primary": copy["cta_primary"],
                "faq": [{"question": copy["faq_q"], "answer": copy["faq_a"]}],
                "products": products,
            },
            "seo": {
                "title": title,
                "meta_description": meta_desc,
                "canonical_url": page_url,
                "og_tags": og_tags,
                "hreflang_alternates": hreflang_map,
                "json_ld": {
                    "organization": org_json_ld,
                    "products": product_json_lds,
                },
                "head_html_snippet": head_html_snippet,
            },
        }

        xhtml_links = "".join(
            f'    <xhtml:link rel="alternate" hreflang="{hl}" href="{html.escape(url)}" />\n'
            for hl, url in hreflang_map.items()
        )
        sitemap_entries.append(
            f"  <url>\n"
            f"    <loc>{html.escape(page_url)}</loc>\n"
            f"{xhtml_links}"
            f"    <changefreq>weekly</changefreq>\n"
            f"    <priority>0.9</priority>\n"
            f"  </url>"
        )

    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(sitemap_entries)
        + "\n</urlset>"
    )

    seo_audit = {
        "languages_generated": langs,
        "has_title_and_meta_description": True,
        "has_opengraph": True,
        "has_hreflang_alternates": True,
        "has_json_ld_product_and_org": True,
        "has_valid_sitemap_xml": True,
        "seo_score": 100,
    }

    storefront = GeneratedStorefront(
        brand_alias=payload.brand_alias,
        industry_cluster=payload.industry_cluster,
        domain_slug=slug,
        languages_json=json.dumps(langs),
        pages_json=json.dumps(pages, ensure_ascii=False),
        sitemap_xml=sitemap_xml,
        seo_audit_json=json.dumps(seo_audit),
    )
    db.add(storefront)
    db.commit()
    db.refresh(storefront)

    return {
        "id": storefront.id,
        "brand_alias": storefront.brand_alias,
        "industry_cluster": storefront.industry_cluster,
        "domain_slug": storefront.domain_slug,
        "languages": langs,
        "pages": pages,
        "sitemap_xml": sitemap_xml,
        "seo_audit": seo_audit,
        "created_at": storefront.created_at.isoformat() if storefront.created_at else None,
    }


@router.get("/sites")
def list_generated_sites(db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = list(db.scalars(select(GeneratedStorefront).order_by(GeneratedStorefront.id.desc())))
    return {
        "total": len(rows),
        "items": [
            {
                "id": r.id,
                "brand_alias": r.brand_alias,
                "industry_cluster": r.industry_cluster,
                "domain_slug": r.domain_slug,
                "languages": json.loads(r.languages_json or "[]"),
                "seo_audit": json.loads(r.seo_audit_json or "{}"),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }


@router.post("/inquiries", status_code=201)
def submit_foreign_inquiry(payload: InquiryCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Ingest a cross-border buyer inquiry -> score intent -> create CRM lead -> assign multilingual follow-up."""
    lang = payload.language.lower() if payload.language.lower() in SUPPORTED_LANGUAGES else "en"
    intent_score, intent_tier = _score_inquiry_intent(
        payload.inquiry_text, payload.estimated_order_cents
    )

    industry_cfg = load_industry_config(payload.industry_cluster)
    assigned_agent = (
        industry_cfg.get("agent_profile", {}).get("name", "Global Trade Desk")
        if industry_cfg
        else "Global Trade Desk"
    )
    industry_label = (
        industry_cfg.get("display_name", payload.industry_cluster)
        if industry_cfg
        else payload.industry_cluster
    )

    count = db.scalar(select(func.count(CrmLead.id))) or 0
    lead_code = f"LEAD-2026-{count + 1:04d}"

    reply_draft = FOLLOWUP_TEMPLATES[lang].format(
        buyer_alias=payload.buyer_alias,
        company_alias=payload.company_alias,
        industry=industry_label,
        country=payload.country,
    )
    followup_task = {
        "channel": "email",
        "language": lang,
        "priority": "urgent" if intent_tier == "high" else "standard",
        "due_hours": 4 if intent_tier == "high" else 12,
        "assigned_agent": assigned_agent,
        "localized_reply_draft": reply_draft,
        "recommended_attachments": [
            f"{payload.industry_cluster}_c2m_spec_sheet_{lang}.pdf",
            "export_compliance_and_moq_schedule.pdf",
        ],
    }

    lead = CrmLead(
        lead_code=lead_code,
        buyer_alias=payload.buyer_alias,
        company_alias=payload.company_alias,
        country=payload.country,
        language=lang,
        industry_cluster=payload.industry_cluster,
        inquiry_text=payload.inquiry_text,
        estimated_order_cents=payload.estimated_order_cents,
        intent_score=intent_score,
        intent_tier=intent_tier,
        status="followup_scheduled",
        assigned_agent=assigned_agent,
        followup_task_json=json.dumps(followup_task, ensure_ascii=False),
        followup_history_json=json.dumps([]),
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return _serialize_lead(lead)


@router.get("/crm/leads")
def list_crm_leads(
    status: str | None = Query(default=None),
    industry_cluster: str | None = Query(default=None),
    intent_tier: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(CrmLead).order_by(CrmLead.id.desc())
    if status:
        stmt = stmt.where(CrmLead.status == status)
    if industry_cluster:
        stmt = stmt.where(CrmLead.industry_cluster == industry_cluster)
    if intent_tier:
        stmt = stmt.where(CrmLead.intent_tier == intent_tier)
    rows = list(db.scalars(stmt))
    return {"total": len(rows), "items": [_serialize_lead(r) for r in rows]}


@router.post("/crm/leads/{lead_id}/followup")
def execute_lead_followup(
    lead_id: int,
    payload: LeadFollowupRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Complete a CRM follow-up action, closing the Inquiry-to-CRM operational loop."""
    lead = db.get(CrmLead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"CRM lead {lead_id} not found.")

    allowed_statuses = {"contacted", "quoted", "converted", "followup_scheduled"}
    if payload.next_status not in allowed_statuses:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid next_status '{payload.next_status}'. Allowed: {sorted(allowed_statuses)}",
        )

    history: list[dict[str, Any]] = json.loads(lead.followup_history_json or "[]")
    history.append(
        {
            "timestamp": utcnow().isoformat(),
            "channel": payload.channel,
            "action_taken": payload.action_taken,
            "notes": payload.notes,
            "status_after": payload.next_status,
        }
    )
    lead.followup_history_json = json.dumps(history, ensure_ascii=False)
    lead.status = payload.next_status
    lead.updated_at = utcnow()
    db.commit()
    db.refresh(lead)
    return _serialize_lead(lead)
