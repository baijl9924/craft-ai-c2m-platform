"""Deterministic SVG craft artwork & cultural pattern generator.

Produces crisp, self-contained vector previews (no external image hosts,
no binary dependencies) for gold jewelry, classical hardwood furniture,
footwear/apparel, cultural pattern swatches, and style-transfer outputs.
"""

from __future__ import annotations

import hashlib
import html
from typing import Sequence

DEFAULT_PALETTES: dict[str, list[str]] = {
    "gold_jewelry": ["#D4AF37", "#8B6914", "#1B3B4B", "#F6E7C1"],
    "hardwood_furniture": ["#6E3219", "#3B1A0D", "#C79A5B", "#EAE0D0"],
    "footwear_apparel": ["#1B5E63", "#D95D39", "#F3EDE2", "#202A36"],
}


def _seed_int(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def _safe(text: str) -> str:
    return html.escape(text or "", quote=True)


def pick_palette(industry_cluster: str, custom_colors: Sequence[str] | None = None) -> list[str]:
    if custom_colors and len(custom_colors) >= 2:
        palette = list(custom_colors)
        fallback = DEFAULT_PALETTES.get(industry_cluster, DEFAULT_PALETTES["gold_jewelry"])
        while len(palette) < 4:
            palette.append(fallback[len(palette) % len(fallback)])
        return palette[:4]
    return list(DEFAULT_PALETTES.get(industry_cluster, DEFAULT_PALETTES["gold_jewelry"]))


def generate_pattern_svg(
    name: str,
    motif_tags: Sequence[str],
    colors: Sequence[str],
    industry_cluster: str = "gold_jewelry",
) -> str:
    """Generate a repeating cultural pattern tile SVG preview."""
    palette = pick_palette(industry_cluster, colors)
    c_primary, c_deep, c_accent, c_bg = palette
    seed = _seed_int(f"{name}:{'-'.join(motif_tags)}")
    tags_lower = " ".join(motif_tags).lower()

    if "wave" in tags_lower or "maritime" in tags_lower or "sea" in tags_lower:
        motif_paths = f"""
        <path d="M0 70 Q30 35 60 70 T120 70 T180 70 T240 70" fill="none" stroke="{c_primary}" stroke-width="4"/>
        <path d="M0 110 Q30 75 60 110 T120 110 T180 110 T240 110" fill="none" stroke="{c_accent}" stroke-width="3"/>
        <path d="M0 150 Q30 115 60 150 T120 150 T180 150 T240 150" fill="none" stroke="{c_primary}" stroke-width="4"/>
        <circle cx="60" cy="52" r="7" fill="{c_primary}" opacity="0.85"/>
        <circle cx="180" cy="52" r="7" fill="{c_primary}" opacity="0.85"/>
        <circle cx="120" cy="132" r="6" fill="{c_accent}" opacity="0.85"/>
        """
    elif "cloud" in tags_lower or "scroll" in tags_lower or "ruyi" in tags_lower:
        motif_paths = f"""
        <path d="M30 110 C30 75 75 75 85 100 C95 65 145 65 155 100 C165 75 210 75 210 110 C210 135 170 142 150 130 C135 148 105 148 90 130 C70 142 30 135 30 110 Z"
              fill="{c_primary}" fill-opacity="0.22" stroke="{c_primary}" stroke-width="3.5"/>
        <path d="M55 110 Q90 88 120 110 T185 110" fill="none" stroke="{c_accent}" stroke-width="2.5"/>
        <rect x="18" y="18" width="204" height="164" rx="14" fill="none" stroke="{c_deep}" stroke-width="2" stroke-dasharray="6 4"/>
        """
    elif "lattice" in tags_lower or "fretwork" in tags_lower or "geometric" in tags_lower:
        motif_paths = f"""
        <rect x="24" y="24" width="192" height="152" fill="none" stroke="{c_primary}" stroke-width="3"/>
        <path d="M24 62 H190 V138 H50 V84 H158 V116 H84" fill="none" stroke="{c_accent}" stroke-width="4" stroke-linejoin="miter"/>
        <path d="M24 100 H216 M120 24 V176" stroke="{c_deep}" stroke-width="1.5" opacity="0.45"/>
        """
    else:
        angle = 20 + (seed % 40)
        motif_paths = f"""
        <g transform="translate(120,100)">
          <circle r="62" fill="none" stroke="{c_primary}" stroke-width="3"/>
          <circle r="40" fill="none" stroke="{c_accent}" stroke-width="2.5" stroke-dasharray="5 3"/>
          <polygon points="0,-58 14,-14 58,0 14,14 0,58 -14,14 -58,0 -14,-14"
                   fill="{c_primary}" fill-opacity="0.25" stroke="{c_deep}" stroke-width="2.5"
                   transform="rotate({angle})"/>
          <circle r="11" fill="{c_accent}"/>
        </g>
        """

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 200" width="240" height="200">'
        f'<rect width="240" height="200" rx="12" fill="{c_bg}"/>'
        f'{motif_paths}'
        f'<rect x="10" y="168" width="220" height="22" rx="6" fill="{c_deep}" fill-opacity="0.88"/>'
        f'<text x="120" y="183" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#FFFFFF">'
        f'{_safe(name[:28])}</text>'
        f"</svg>"
    )


def generate_concept_svg(
    title: str,
    industry_cluster: str,
    base_form: str,
    material: str,
    palette: Sequence[str],
    pattern_name: str | None = None,
) -> str:
    """Generate a deterministic, craft-specific product concept SVG blueprint."""
    c_primary, c_deep, c_accent, c_bg = pick_palette(industry_cluster, palette)
    form_l = (base_form or "").lower()
    badge = _safe(f"{material.replace('_', ' ').upper()} · {base_form.replace('_', ' ').title()}")
    pattern_line = f"Motif Overlay: {_safe(pattern_name)}" if pattern_name else "AI Co-Creation Concept Blueprint"

    if industry_cluster == "hardwood_furniture":
        if "chair" in form_l:
            body = f"""
            <g stroke="{c_deep}" stroke-width="3" fill="{c_primary}">
              <path d="M115 62 C115 48 205 48 205 62 L205 128 L115 128 Z" fill-opacity="0.25"/>
              <path d="M135 66 Q160 54 185 66 L180 124 Q160 112 140 124 Z" fill="{c_primary}" fill-opacity="0.72"/>
              <rect x="106" y="128" width="108" height="16" rx="3"/>
              <line x1="115" y1="144" x2="112" y2="205" stroke-width="6"/>
              <line x1="205" y1="144" x2="208" y2="205" stroke-width="6"/>
              <line x1="114" y1="184" x2="206" y2="184" stroke="{c_accent}" stroke-width="4"/>
              <path d="M100 102 Q114 96 115 128 M220 102 Q206 96 205 128" fill="none" stroke-width="5"/>
            </g>
            """
        elif "cabinet" in form_l:
            body = f"""
            <g stroke="{c_deep}" stroke-width="3">
              <rect x="92" y="54" width="136" height="148" rx="4" fill="{c_primary}" fill-opacity="0.22"/>
              <rect x="104" y="66" width="52" height="86" fill="{c_primary}" fill-opacity="0.55"/>
              <rect x="164" y="66" width="52" height="86" fill="{c_primary}" fill-opacity="0.55"/>
              <circle cx="150" cy="109" r="5" fill="{c_accent}"/>
              <circle cx="170" cy="109" r="5" fill="{c_accent}"/>
              <path d="M104 166 H216 M124 84 H136 V134 H124 Z M184 84 H196 V134 H184 Z" fill="none" stroke="{c_accent}" stroke-width="2.5"/>
            </g>
            """
        else:
            # Classical Ming tea table / console with mortise-and-tenon callout
            body = f"""
            <g stroke="{c_deep}" stroke-width="3">
              <rect x="52" y="88" width="216" height="18" rx="4" fill="{c_primary}"/>
              <rect x="74" y="106" width="172" height="16" fill="{c_accent}" fill-opacity="0.45"/>
              <path d="M84 114 Q112 104 140 114 T196 114 T236 114" fill="none" stroke="{c_deep}" stroke-width="2"/>
              <rect x="76" y="122" width="14" height="76" fill="{c_primary}"/>
              <rect x="230" y="122" width="14" height="76" fill="{c_primary}"/>
              <line x1="90" y1="172" x2="230" y2="172" stroke="{c_deep}" stroke-width="4"/>
              <circle cx="83" cy="114" r="5" fill="#FFFFFF" stroke="{c_accent}" stroke-width="2"/>
              <text x="160" y="76" text-anchor="middle" font-size="10" font-family="sans-serif" fill="{c_deep}">Mortise-and-Tenon Ratio 0.65 · EMC 10%</text>
            </g>
            """
    elif industry_cluster == "footwear_apparel":
        body = f"""
        <g stroke="{c_deep}" stroke-width="3">
          <path d="M62 162 L92 108 L138 122 C164 128 196 130 236 144 C252 150 256 168 240 174 L68 174 C58 174 56 168 62 162 Z"
                fill="{c_primary}" fill-opacity="0.82"/>
          <path d="M64 174 H244 C252 174 252 186 240 186 H68 C58 186 58 174 64 174 Z" fill="{c_accent}"/>
          <path d="M108 134 Q142 122 174 140 T228 152" fill="none" stroke="{c_bg}" stroke-width="3"/>
        </g>
        """
    else:
        # Gold & jewelry (ring, bangle, brooch, or pendant)
        if "ring" in form_l:
            body = f"""
            <g>
              <circle cx="160" cy="142" r="50" fill="none" stroke="{c_primary}" stroke-width="14"/>
              <circle cx="160" cy="142" r="50" fill="none" stroke="{c_deep}" stroke-width="2"/>
              <polygon points="160,64 184,86 160,104 136,86" fill="{c_accent}" stroke="{c_deep}" stroke-width="2.5"/>
              <line x1="142" y1="86" x2="148" y2="96" stroke="{c_primary}" stroke-width="4"/>
              <line x1="178" y1="86" x2="172" y2="96" stroke="{c_primary}" stroke-width="4"/>
              <text x="160" y="146" text-anchor="middle" font-size="10" font-family="sans-serif" fill="{c_deep}">Au750 / 4-Prong Basket</text>
            </g>
            """
        elif "bangle" in form_l or "cuff" in form_l:
            body = f"""
            <g>
              <ellipse cx="160" cy="134" rx="76" ry="48" fill="none" stroke="{c_primary}" stroke-width="16"/>
              <ellipse cx="160" cy="134" rx="76" ry="48" fill="none" stroke="{c_deep}" stroke-width="2"/>
              <path d="M98 134 Q128 112 160 134 T222 134" fill="none" stroke="{c_accent}" stroke-width="3"/>
            </g>
            """
        else:
            # Filigree medallion / coastal pendant
            body = f"""
            <g>
              <circle cx="160" cy="64" r="10" fill="none" stroke="{c_primary}" stroke-width="4"/>
              <circle cx="160" cy="136" r="56" fill="{c_primary}" fill-opacity="0.22" stroke="{c_primary}" stroke-width="6"/>
              <circle cx="160" cy="136" r="42" fill="none" stroke="{c_deep}" stroke-width="2" stroke-dasharray="5 3"/>
              <path d="M114 142 Q137 114 160 142 T206 142" fill="none" stroke="{c_primary}" stroke-width="4"/>
              <path d="M122 154 Q141 132 160 154 T198 154" fill="none" stroke="{c_accent}" stroke-width="3"/>
              <polygon points="160,104 170,122 160,136 150,122" fill="{c_accent}" stroke="{c_deep}" stroke-width="1.5"/>
            </g>
            """

    swatches = "".join(
        f'<rect x="{22 + idx * 24}" y="216" width="18" height="12" rx="3" fill="{col}" stroke="#222" stroke-width="0.6"/>'
        for idx, col in enumerate(palette[:4])
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 244" width="320" height="244">'
        f'<rect width="320" height="244" rx="14" fill="{c_bg}"/>'
        f'<rect x="8" y="8" width="304" height="228" rx="10" fill="none" stroke="{c_deep}" stroke-opacity="0.25" stroke-width="1.5"/>'
        f'<text x="20" y="28" font-family="sans-serif" font-size="12" font-weight="bold" fill="{c_deep}">{_safe(title[:34])}</text>'
        f'<text x="20" y="43" font-family="sans-serif" font-size="10" fill="{c_deep}" opacity="0.78">{pattern_line[:44]}</text>'
        f'{body}'
        f'{swatches}'
        f'<text x="300" y="226" text-anchor="end" font-family="sans-serif" font-size="9.5" fill="{c_deep}">{badge[:36]}</text>'
        f"</svg>"
    )
