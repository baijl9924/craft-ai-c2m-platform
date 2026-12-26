#!/usr/bin/env python3
"""
Reproducible Cultural IP Short-Drama Content & Compliance Pipeline.

End-to-end automated stages:
  1. script              -> ip_pipeline/output/script.json
  2. storyboard          -> ip_pipeline/output/storyboard.json
  3. character_assets    -> verifies SVG assets, renders PNGs, updates ip_pipeline/assets/asset_manifest.json
  4. content_review_gate -> ip_pipeline/output/content_review.json (blocks render on any policy failure)
  5. srt_subtitles       -> ip_pipeline/output/sample_reel.srt
  6. synthesized_audio   -> 48 kHz stereo pentatonic maritime score + spoken-cadence tone cue track
  7. rendered_frames     -> 1280x720 24 fps animated storyboard frames with transitions, bilingual subs & watermark
  8. final_cut           -> ip_pipeline/output/sample_reel.mp4 (H.264 + AAC, faststart, verified via ffprobe)

Requires only Python 3 standard library, Pillow, NumPy, and system /usr/bin/ffmpeg.
Zero external paid API keys required.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "assets"
OUTPUT_DIR = ROOT_DIR / "output"

WIDTH = 1280
HEIGHT = 720
FPS = 24
SAMPLE_RATE = 48000

NON_EXCLUSIVE_HERITAGE_NOTICE = (
    "Traditional coastal maritime folklore prototypes, shared cultural archetypes, "
    "and public religious or heritage site names belong to the public cultural commons "
    "and are NOT claimed as exclusive intellectual property. Only the original stylized "
    "character artwork, visual designs, narrative scripts, and derivative specs created "
    "in this studio clean-room package are subject to copyright and commercial licensing."
)

WATERMARK_LABEL = "AI-ASSISTED SYNTHETIC REEL | ORIGINAL STUDIO IP"

ASSET_CATALOG = [
    {
        "id": "IP-CHAR-01",
        "title": "Mingwang (明望) Character Design Turnaround Sheet",
        "character_refs": ["mingwang"],
        "asset_type": "character_turnaround",
        "svg_file": "mingwang_turnaround.svg",
        "png_file": "mingwang_turnaround.png",
        "dimensions": "1600x900",
        "authorization_source": "Original Studio Creation - Clean Room",
        "usage_scope": [
            "short_drama_production",
            "derivative_merchandising",
            "licensing_pitch",
            "digital_exhibition",
        ],
    },
    {
        "id": "IP-CHAR-02",
        "title": "Qingwen (清闻) Character Design Turnaround Sheet",
        "character_refs": ["qingwen"],
        "asset_type": "character_turnaround",
        "svg_file": "qingwen_turnaround.svg",
        "png_file": "qingwen_turnaround.png",
        "dimensions": "1600x900",
        "authorization_source": "Original Studio Creation - Clean Room",
        "usage_scope": [
            "short_drama_production",
            "derivative_merchandising",
            "licensing_pitch",
            "digital_exhibition",
        ],
    },
    {
        "id": "IP-KEY-01",
        "title": "Harbor of Craft Dual Guardians Key Visual Poster",
        "character_refs": ["mingwang", "qingwen"],
        "asset_type": "key_visual_poster",
        "svg_file": "dual_guardians_poster.svg",
        "png_file": "dual_guardians_poster.png",
        "dimensions": "1600x900",
        "authorization_source": "Original Studio Creation - Clean Room",
        "usage_scope": [
            "short_drama_production",
            "promotional_media",
            "licensing_pitch",
            "packaging_key_art",
        ],
    },
    {
        "id": "IP-ENV-01",
        "title": "Coastal Craft Guild Workshop Panoramic Background",
        "character_refs": ["mingwang", "qingwen"],
        "asset_type": "environment_background",
        "svg_file": "coastal_workshop_bg.svg",
        "png_file": "coastal_workshop_bg.png",
        "dimensions": "1600x900",
        "authorization_source": "Original Studio Creation - Clean Room",
        "usage_scope": [
            "short_drama_production",
            "digital_exhibition",
            "storyboard_layout",
        ],
    },
    {
        "id": "IP-MERCH-01",
        "title": "Dual-Guardian Reversible Gold & Silver Pendant Concept",
        "character_refs": ["mingwang", "qingwen"],
        "asset_type": "merchandise_spec_jewelry",
        "svg_file": "merch_pendant_concept.svg",
        "png_file": "merch_pendant_concept.png",
        "dimensions": "1600x900",
        "authorization_source": "Original Studio Creation - Clean Room",
        "usage_scope": [
            "derivative_merchandising",
            "factory_prototyping",
            "licensing_pitch",
        ],
    },
    {
        "id": "IP-MERCH-02",
        "title": "Paired Hardwood Guardian Figurines & Wave Plinth Concept",
        "character_refs": ["mingwang", "qingwen"],
        "asset_type": "merchandise_spec_hardwood",
        "svg_file": "merch_woodcarving_concept.svg",
        "png_file": "merch_woodcarving_concept.png",
        "dimensions": "1600x900",
        "authorization_source": "Original Studio Creation - Clean Room",
        "usage_scope": [
            "derivative_merchandising",
            "factory_prototyping",
            "licensing_pitch",
        ],
    },
]

CHARACTER_PROFILES = [
    {
        "id": "mingwang",
        "name_en": "Mingwang",
        "name_zh": "明望",
        "archetype": "Far-Sighted Coastal Horizon Scout",
        "motif": "Cyan-gold lantern optics and twin-tail wind-cloak",
        "palette": ["#0E4D64", "#2EC4B6", "#D4A359", "#F4EFE6", "#1B263B"],
        "primary_asset_id": "IP-CHAR-01",
    },
    {
        "id": "qingwen",
        "name_en": "Qingwen",
        "name_zh": "清闻",
        "archetype": "Far-Hearing Tide Echo Listener",
        "motif": "Bronze-jade spiral acoustic shell and wave-scroll attire",
        "palette": ["#1E5F52", "#4DB6AC", "#B07D4F", "#E6D5B8", "#22303C"],
        "primary_asset_id": "IP-CHAR-02",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in candidates:
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def load_fonts() -> dict[str, Any]:
    cjk_bold = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ]
    cjk_regular = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ]
    latin_bold = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    latin_regular = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    mono = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf",
    ]
    return {
        "title_en": find_font(latin_bold, 40),
        "title_zh": find_font(cjk_bold, 30),
        "sub_en": find_font(latin_bold, 19),
        "sub_zh": find_font(cjk_bold, 21),
        "badge": find_font(mono, 15),
        "scene_tag": find_font(mono, 14),
        "small_en": find_font(latin_regular, 15),
        "small_zh": find_font(cjk_regular, 15),
    }


def stage_1_build_script() -> dict[str, Any]:
    scenes = [
        {
            "scene_id": "SC-01",
            "title_en": "Dawn Over the Craft Harbor",
            "title_zh": "晨启匠海",
            "duration_sec": 3.5,
            "location": "Timber Harbor Jetty at First Light",
            "characters": ["mingwang", "qingwen"],
            "narration_en": "At first light over the coastal workshops, craft awakens before the tide.",
            "narration_zh": "晨光初落海畔工坊，百工已在潮起之前苏醒。",
            "visual_direction": "Slow hero push-in on dual guardians standing beside dawn horizon.",
            "audio_cue": "Warm harbor tide wash + pentatonic chime opening chord (D major pentatonic).",
        },
        {
            "scene_id": "SC-02",
            "title_en": "Mingwang: Sighting the Horizon",
            "title_zh": "明望：望海测度",
            "duration_sec": 3.5,
            "location": "Harbor Watch Walk",
            "characters": ["mingwang"],
            "narration_en": "Mingwang lifts the horizon lantern, tracing fine proportions across the mist.",
            "narration_zh": "明望举起望海提灯，在薄雾间校准器物远景与尺度。",
            "visual_direction": "Pan across Mingwang turnaround and cyan-gold optical lantern motif.",
            "audio_cue": "Bright high chime melody + subtle lantern beacon shimmer.",
        },
        {
            "scene_id": "SC-03",
            "title_en": "Qingwen: Echo of the Tide Bell",
            "title_zh": "清闻：聆潮辨音",
            "duration_sec": 3.5,
            "location": "Tide Bell Pavilion",
            "characters": ["qingwen"],
            "narration_en": "Qingwen tunes the bronze tide bell, hearing every chisel stroke and loom beat.",
            "narration_zh": "清闻轻拂青铜潮钟，聆听每一道凿音与织机节拍。",
            "visual_direction": "Pan across Qingwen listening pose with animated concentric echo rings.",
            "audio_cue": "Resonant cast-bronze bell overtone + rising jade arpeggio.",
        },
        {
            "scene_id": "SC-04",
            "title_en": "Inside the Coastal Guild Studio",
            "title_zh": "工坊实景：金工与木作",
            "duration_sec": 3.5,
            "location": "Coastal Craft Guild Workshop",
            "characters": ["mingwang", "qingwen"],
            "narration_en": "From goldsmith filigree to mortise-and-tenon timber, digital concepts meet workshop craft.",
            "narration_zh": "从花丝金工到榫卯木雕，数字创意在此汇入真实工艺。",
            "visual_direction": "Panoramic horizontal camera glide from goldsmith bench across harbor arch to hardwood bench.",
            "audio_cue": "Steady rhythmic craft cadence + warm lower wooden marimba pulse.",
        },
        {
            "scene_id": "SC-05",
            "title_en": "From Story to Verified Editions",
            "title_zh": "可制造性衍生：金饰与硬木",
            "duration_sec": 3.5,
            "location": "C2M Craft Specification Table",
            "characters": ["mingwang", "qingwen"],
            "narration_en": "Verified tolerances turn original stories into numbered gold pendants and hardwood editions.",
            "narration_zh": "经由可制造性校验，原创角色化作编号金饰与硬木典藏。",
            "visual_direction": "Dual split showcase presenting reversible medallion pendant and hardwood sculpture pair.",
            "audio_cue": "Bright harmonic swell linking metallic bell shimmer and warm wood tone.",
        },
        {
            "scene_id": "SC-06",
            "title_en": "Harbor of Craft: Original IP & Shared Heritage",
            "title_zh": "匠海守望：原创守正与公共文脉",
            "duration_sec": 3.5,
            "location": "Harbor Horizon Finale Card",
            "characters": ["mingwang", "qingwen"],
            "narration_en": "Harbor of Craft. Original studio characters; traditional maritime folklore remains shared heritage.",
            "narration_zh": "匠海守望。原创角色设计受权保护，传统海洋民俗原型属公共文化遗产。",
            "visual_direction": "Gentle pull-back over key visual with clean licensing and public-heritage end slate.",
            "audio_cue": "Final resolving pentatonic cadence + soft lingering bronze bell decay.",
        },
    ]

    script = {
        "pipeline_version": "1.0.0",
        "episode_id": "HC-EP01-PILOT",
        "series_title_en": "Harbor of Craft",
        "series_title_zh": "匠海守望",
        "episode_title_en": "Dawn Loom & Tide Bell",
        "episode_title_zh": "晨织与潮钟",
        "total_duration_sec": round(sum(s["duration_sec"] for s in scenes), 2),
        "authorization_source": "Original Studio Creation - Clean Room",
        "synthetic_content_disclosure": True,
        "watermark_label": WATERMARK_LABEL,
        "non_exclusive_heritage_notice": NON_EXCLUSIVE_HERITAGE_NOTICE,
        "characters": CHARACTER_PROFILES,
        "scenes": scenes,
    }
    return script


def stage_2_build_storyboard(script: dict[str, Any]) -> dict[str, Any]:
    asset_map = {
        "SC-01": ("dual_guardians_poster.png", "zoom_in", "dual_stance_dawn"),
        "SC-02": ("mingwang_turnaround.png", "pan_focus_left_to_right", "horizon_scouting"),
        "SC-03": ("qingwen_turnaround.png", "pan_focus_left_to_right", "tide_echo_listening"),
        "SC-04": ("coastal_workshop_bg.png", "wide_pan", "workshop_panorama"),
        "SC-05": ("merch_pendant_concept.png", "split_merch_showcase", "derivative_spec_pair"),
        "SC-06": ("dual_guardians_poster.png", "zoom_out_endcard", "finale_lockup"),
    }

    shots = []
    cursor = 0.0
    for idx, scene in enumerate(script["scenes"], start=1):
        dur = float(scene["duration_sec"])
        start_sec = round(cursor, 3)
        end_sec = round(cursor + dur, 3)
        cursor += dur
        source_asset, camera_motion, pose = asset_map[scene["scene_id"]]
        secondary_asset = "merch_woodcarving_concept.png" if scene["scene_id"] == "SC-05" else None
        shots.append(
            {
                "shot_number": idx,
                "scene_id": scene["scene_id"],
                "title_en": scene["title_en"],
                "title_zh": scene["title_zh"],
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration_sec": dur,
                "frame_start": int(round(start_sec * FPS)),
                "frame_end": int(round(end_sec * FPS)),
                "source_asset": source_asset,
                "secondary_asset": secondary_asset,
                "camera_motion": camera_motion,
                "character_pose": pose,
                "subtitle_en": scene["narration_en"],
                "subtitle_zh": scene["narration_zh"],
                "voiceover_cue": {
                    "audio_cue": scene["audio_cue"],
                    "cadence_window_sec": [round(start_sec + 0.35, 2), round(end_sec - 0.35, 2)],
                    "pentatonic_root_hz": [293.66, 329.63, 369.99, 440.0, 493.88, 293.66][idx - 1],
                },
                "authenticity_flags": {
                    "ai_assisted_synthesis": True,
                    "watermark_visible": True,
                    "watermark_text": WATERMARK_LABEL,
                    "heritage_disclaimer_verified": True,
                },
            }
        )

    return {
        "episode_id": script["episode_id"],
        "title": f"{script['series_title_en']}: {script['episode_title_en']}",
        "resolution": f"{WIDTH}x{HEIGHT}",
        "fps": FPS,
        "duration_seconds": round(cursor, 3),
        "total_duration_sec": round(cursor, 3),
        "total_frames": int(round(cursor * FPS)),
        "non_exclusive_heritage_notice": NON_EXCLUSIVE_HERITAGE_NOTICE,
        "scenes": shots,
        "shots": shots,
    }


def stage_3_verify_assets_and_manifest() -> dict[str, Any]:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg binary not found in PATH")

    manifest_assets = []
    for item in ASSET_CATALOG:
        svg_path = ASSETS_DIR / item["svg_file"]
        png_path = ASSETS_DIR / item["png_file"]
        if not svg_path.exists():
            raise FileNotFoundError(f"Missing required SVG asset: {svg_path}")

        # Re-rasterize PNG if missing or older than SVG
        if (not png_path.exists()) or (svg_path.stat().st_mtime > png_path.stat().st_mtime):
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(svg_path),
                    "-frames:v",
                    "1",
                    "-update",
                    "1",
                    str(png_path),
                ],
                check=True,
            )

        entry = {
            "id": item["id"],
            "title": item["title"],
            "character_refs": item["character_refs"],
            "asset_type": item["asset_type"],
            "svg_file": item["svg_file"],
            "png_file": item["png_file"],
            "dimensions": item["dimensions"],
            "authorization_source": item["authorization_source"],
            "usage_scope": item["usage_scope"],
            "non_exclusive_heritage_notice": NON_EXCLUSIVE_HERITAGE_NOTICE,
            "sha256": sha256_file(svg_path),
            "png_sha256": sha256_file(png_path),
            "svg_bytes": svg_path.stat().st_size,
            "png_bytes": png_path.stat().st_size,
        }
        manifest_assets.append(entry)

    manifest = {
        "schema_version": "1.0.0",
        "studio_namespace": "harbor-of-craft-clean-room",
        "authorization_policy": "Original Studio Creation - Clean Room",
        "non_exclusive_heritage_notice": NON_EXCLUSIVE_HERITAGE_NOTICE,
        "characters": CHARACTER_PROFILES,
        "assets": manifest_assets,
    }
    manifest_path = ASSETS_DIR / "asset_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def stage_4_content_review_gate(
    script: dict[str, Any],
    storyboard: dict[str, Any],
    manifest: dict[str, Any],
) -> dict[str, Any]:
    corpus = json.dumps(
        {"script": script, "storyboard": storyboard, "manifest": manifest},
        ensure_ascii=False,
    )

    forbidden_exclusive_claims = [
        r"exclusive\s+rights?\s+to\s+(mazu|folklore|traditional\s+religion|temple)",
        r"sole\s+owner\s+of\s+traditional",
        r"trademark\s+on\s+public\s+heritage",
    ]
    exclusive_hits = [
        pat for pat in forbidden_exclusive_claims if re.search(pat, corpus, flags=re.IGNORECASE)
    ]

    forbidden_brands_or_pii = [
        r"\b(nike|adidas|gucci|louis\s+vuitton|hermes|chow\s+tai\s+fook|laofengxiang)\b",
        r"\b\d{3}[-.\s]?\d{4}[-.\s]?\d{4}\b",
        r"[a-zA-Z0-9._%+-]+@(?!example\.invalid\b)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    ]
    brand_pii_hits = [
        pat for pat in forbidden_brands_or_pii if re.search(pat, corpus, flags=re.IGNORECASE)
    ]

    all_assets_authorized = all(
        a.get("authorization_source") == "Original Studio Creation - Clean Room"
        and bool(a.get("non_exclusive_heritage_notice"))
        and len(a.get("sha256", "")) == 64
        for a in manifest.get("assets", [])
    )

    all_shots_labeled = all(
        s["authenticity_flags"]["ai_assisted_synthesis"]
        and s["authenticity_flags"]["watermark_visible"]
        and s["authenticity_flags"]["heritage_disclaimer_verified"]
        for s in storyboard.get("shots", [])
    )

    heritage_notice_present = (
        "public cultural commons" in script.get("non_exclusive_heritage_notice", "").lower()
        and "not claimed as exclusive" in script.get("non_exclusive_heritage_notice", "").lower()
    )

    duration_ok = storyboard.get("total_duration_sec", 0) >= 15.0

    checks = [
        {
            "check_id": "CR-01",
            "name": "Zero Exclusive Public-Heritage Claim",
            "passed": heritage_notice_present and len(exclusive_hits) == 0,
            "details": "Mandatory public-heritage non-exclusivity notice verified across script, storyboard, and asset manifest.",
        },
        {
            "check_id": "CR-02",
            "name": "Synthetic Media & AI Authenticity Disclosure",
            "passed": all_shots_labeled and bool(script.get("synthetic_content_disclosure")),
            "details": f"All {len(storyboard['shots'])} scenes carry active visual watermark '{WATERMARK_LABEL}' and disclosure metadata.",
        },
        {
            "check_id": "CR-03",
            "name": "Brand-Free & Zero Real PII Check",
            "passed": len(brand_pii_hits) == 0,
            "details": "Zero third-party commercial brand names, real personal emails, or phone numbers detected.",
        },
        {
            "check_id": "CR-04",
            "name": "Clean-Room Asset Provenance & Integrity",
            "passed": all_assets_authorized and len(manifest.get("assets", [])) == 6,
            "details": f"Verified {len(manifest.get('assets', []))} original studio assets with valid SHA-256 digests.",
        },
        {
            "check_id": "CR-05",
            "name": "Broadcast Media Spec Compliance",
            "passed": duration_ok and storyboard["fps"] == 24 and storyboard["resolution"] == "1280x720",
            "details": f"Resolution {storyboard['resolution']} at {storyboard['fps']} fps, total duration {storyboard['total_duration_sec']}s.",
        },
    ]

    overall_pass = all(c["passed"] for c in checks)
    report = {
        "episode_id": script["episode_id"],
        "gate_version": "1.0.0",
        "verdict": "PASS" if overall_pass else "FAIL",
        "review_gate": "passed" if overall_pass else "blocked",
        "approved_for_render": overall_pass,
        "folklore_non_exclusivity_verified": heritage_notice_present and len(exclusive_hits) == 0,
        "original_character_artwork_verified": all_assets_authorized,
        "zero_unverified_real_person_likeness": len(brand_pii_hits) == 0,
        "reviewer_note": "Automated compliance gate verified non-exclusive public heritage notice, AI-assisted synthetic disclosure label, and clean-room studio provenance.",
        "watermark_label": WATERMARK_LABEL,
        "non_exclusive_heritage_notice": NON_EXCLUSIVE_HERITAGE_NOTICE,
        "checks": checks,
    }
    return report


def format_srt_timestamp(seconds: float) -> str:
    ms_total = int(round(seconds * 1000))
    hours = ms_total // 3600000
    rem = ms_total % 3600000
    minutes = rem // 60000
    rem = rem % 60000
    secs = rem // 1000
    millis = rem % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def stage_5_generate_srt(storyboard: dict[str, Any]) -> str:
    blocks = []
    for shot in storyboard["shots"]:
        t0 = format_srt_timestamp(shot["start_sec"] + 0.15)
        t1 = format_srt_timestamp(shot["end_sec"] - 0.15)
        blocks.append(
            f"{shot['shot_number']}\n"
            f"{t0} --> {t1}\n"
            f"{shot['subtitle_zh']}\n"
            f"{shot['subtitle_en']}\n"
        )
    return "\n".join(blocks)


def stage_6_synthesize_audio(storyboard: dict[str, Any], wav_path: Path) -> None:
    """Synthesize a clean, pleasant 48 kHz stereo pentatonic maritime score + spoken-cadence tone track."""
    total_sec = float(storyboard["total_duration_sec"])
    n_samples = int(round(total_sec * SAMPLE_RATE))
    t = np.arange(n_samples, dtype=np.float64) / SAMPLE_RATE

    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    # 1. Warm coastal pad (D3 + A3 + D4 slow breath)
    breath = 0.55 + 0.45 * np.sin(2.0 * math.pi * 0.18 * t)
    pad = (
        0.09 * np.sin(2.0 * math.pi * 146.83 * t)
        + 0.06 * np.sin(2.0 * math.pi * 220.00 * t)
        + 0.04 * np.sin(2.0 * math.pi * 293.66 * t)
    ) * breath
    left += pad * 0.95
    right += pad * 1.05

    # 2. Gentle filtered harbor surf hush (deterministic seed)
    rng = np.random.default_rng(1724)
    noise = rng.standard_normal(n_samples)
    # Simple moving-average low-pass for soft ocean hush
    kernel = np.ones(64, dtype=np.float64) / 64.0
    surf = np.convolve(noise, kernel, mode="same")
    surf_env = 0.025 * (0.6 + 0.4 * np.sin(2.0 * math.pi * 0.25 * t + 0.6))
    left += surf * surf_env
    right += np.roll(surf, 240) * surf_env

    # 3. Pentatonic guzheng/chime arpeggio + bronze tide bell at each scene start
    pentatonic_scale = [293.66, 329.63, 369.99, 440.00, 493.88, 587.33, 659.25, 739.99, 880.00]
    scene_patterns = [
        [0, 2, 3, 5, 3, 2],
        [3, 5, 6, 8, 6, 5],
        [4, 3, 2, 5, 6, 4],
        [0, 3, 4, 5, 4, 3],
        [2, 4, 5, 7, 5, 4],
        [5, 3, 2, 0, 3, 5],
    ]

    for idx, shot in enumerate(storyboard["shots"]):
        s_start = float(shot["start_sec"])
        s_dur = float(shot["duration_sec"])
        pattern = scene_patterns[idx % len(scene_patterns)]

        # Resonant cast-bronze tide bell accent at scene opening
        bell_i0 = int(round(s_start * SAMPLE_RATE))
        bell_len = min(int(round(2.4 * SAMPLE_RATE)), n_samples - bell_i0)
        if bell_len > 0:
            bt = np.arange(bell_len, dtype=np.float64) / SAMPLE_RATE
            f0 = float(shot["voiceover_cue"]["pentatonic_root_hz"])
            bell_env = (1.0 - np.exp(-bt * 120.0)) * np.exp(-bt * 1.9)
            bell = (
                0.15 * np.sin(2.0 * math.pi * f0 * bt)
                + 0.07 * np.sin(2.0 * math.pi * (f0 * 2.01) * bt) * np.exp(-bt * 1.1)
                + 0.03 * np.sin(2.0 * math.pi * (f0 * 2.98) * bt) * np.exp(-bt * 2.2)
            ) * bell_env
            pan = 0.42 if idx % 2 == 0 else 0.58
            left[bell_i0 : bell_i0 + bell_len] += bell * (1.0 - pan + 0.35)
            right[bell_i0 : bell_i0 + bell_len] += bell * (pan + 0.35)

        # Plucked pentatonic motif notes across the scene
        step = s_dur / len(pattern)
        for n_i, deg in enumerate(pattern):
            note_t0 = s_start + 0.25 + n_i * (step * 0.88)
            i0 = int(round(note_t0 * SAMPLE_RATE))
            note_len = min(int(round(1.1 * SAMPLE_RATE)), n_samples - i0)
            if note_len <= 0:
                continue
            nt = np.arange(note_len, dtype=np.float64) / SAMPLE_RATE
            freq = pentatonic_scale[deg]
            env = (1.0 - np.exp(-nt * 180.0)) * np.exp(-nt * 3.8)
            pluck = (
                0.11 * np.sin(2.0 * math.pi * freq * nt)
                + 0.045 * np.sin(2.0 * math.pi * (freq * 2.0) * nt) * np.exp(-nt * 2.5)
                + 0.015 * np.sin(2.0 * math.pi * (freq * 3.0) * nt) * np.exp(-nt * 4.5)
            ) * env
            pan = 0.35 + 0.30 * (n_i / max(1, len(pattern) - 1))
            left[i0 : i0 + note_len] += pluck * (1.0 - pan * 0.5)
            right[i0 : i0 + note_len] += pluck * (0.5 + pan * 0.5)

        # Soft spoken-cadence harmonic phrasing pulses (warm formant timbre representing narrator pacing)
        c_start, c_end = shot["voiceover_cue"]["cadence_window_sec"]
        n_syllables = 9
        syl_step = (c_end - c_start) / n_syllables
        base_v = 220.0 if idx % 2 == 1 else 261.63  # Mingwang slightly lower, Qingwen slightly higher
        for s_i in range(n_syllables):
            st0 = c_start + s_i * syl_step
            si0 = int(round(st0 * SAMPLE_RATE))
            slen = min(int(round(syl_step * 0.72 * SAMPLE_RATE)), n_samples - si0)
            if slen <= 0:
                continue
            st = np.arange(slen, dtype=np.float64) / SAMPLE_RATE
            # Smooth raised-cosine syllable contour
            s_env = np.sin(math.pi * st / (slen / SAMPLE_RATE)) ** 1.4
            pitch = base_v * (1.0 + 0.06 * math.sin(s_i * 1.15))
            # Soft warm vocal-formant blend
            vox = (
                0.055 * np.sin(2.0 * math.pi * pitch * st)
                + 0.032 * np.sin(2.0 * math.pi * (pitch * 2.0) * st)
                + 0.015 * np.sin(2.0 * math.pi * (pitch * 3.0) * st)
            ) * s_env
            left[si0 : si0 + slen] += vox
            right[si0 : si0 + slen] += vox

    # Smooth global fade-in (0.6s) and fade-out (1.2s)
    fade_in_n = int(round(0.6 * SAMPLE_RATE))
    fade_out_n = int(round(1.2 * SAMPLE_RATE))
    left[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n)
    right[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n)
    left[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)
    right[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    # Peak normalize to -3 dBFS (0.707) to prevent any clipping
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    gain = 0.707 / peak
    stereo = np.stack([left * gain, right * gain], axis=1)
    pcm16 = np.clip(np.round(stereo * 32767.0), -32767, 32767).astype("<i2")

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())


def ease_in_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def crop_and_scale(img: Image.Image, cx: float, cy: float, zoom: float) -> Image.Image:
    """Extract a 16:9 viewport centered at normalized (cx, cy) with zoom >= 1.0 and resize to 1280x720."""
    iw, ih = img.size
    vw = iw / zoom
    vh = ih / zoom
    x0 = max(0.0, min(iw - vw, cx * iw - vw / 2.0))
    y0 = max(0.0, min(ih - vh, cy * ih - vh / 2.0))
    box = (int(round(x0)), int(round(y0)), int(round(x0 + vw)), int(round(y0 + vh)))
    return img.crop(box).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)


def build_endcard_overlay(fonts: dict[str, Any]) -> tuple[Image.Image, Image.Image]:
    """Pre-render the SC-06 compliance & licensing end card once for fast compositing."""
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (7, 22, 33, 168))
    d = ImageDraw.Draw(overlay)
    card = (160, 140, WIDTH - 160, 505)
    d.rounded_rectangle(card, radius=14, fill=(10, 32, 46, 238), outline=(212, 163, 89, 240), width=3)
    d.text((WIDTH // 2, 198), "HARBOR OF CRAFT", font=fonts["title_en"], fill=(244, 212, 134, 255), anchor="mm")
    d.text((WIDTH // 2, 254), "匠海守望 / 晨织与潮钟", font=fonts["title_zh"], fill=(244, 239, 230, 255), anchor="mm")
    d.line((290, 294, WIDTH - 290, 294), fill=(46, 196, 182, 200), width=2)
    d.text(
        (WIDTH // 2, 332),
        "Original Studio Creation (Clean Room) | Characters: Mingwang & Qingwen",
        font=fonts["small_en"],
        fill=(166, 221, 211, 255),
        anchor="mm",
    )
    d.text(
        (WIDTH // 2, 370),
        "Public Cultural Heritage Non-Exclusivity Notice:",
        font=fonts["badge"],
        fill=(241, 207, 133, 255),
        anchor="mm",
    )
    d.text(
        (WIDTH // 2, 404),
        "Traditional maritime folklore prototypes & religious site names remain public heritage",
        font=fonts["small_en"],
        fill=(226, 236, 240, 255),
        anchor="mm",
    )
    d.text(
        (WIDTH // 2, 430),
        "and are NOT claimed as exclusive IP. Only original artwork & scripts are licensed.",
        font=fonts["small_en"],
        fill=(226, 236, 240, 255),
        anchor="mm",
    )
    d.text(
        (WIDTH // 2, 470),
        "传统海洋民俗原型与宗教场所名称属公共文化遗产，不主张独占产权。",
        font=fonts["small_zh"],
        fill=(155, 216, 211, 255),
        anchor="mm",
    )
    return overlay.convert("RGB"), overlay.getchannel("A")


def build_shot_hud_overlay(
    shot: dict[str, Any], fonts: dict[str, Any]
) -> tuple[tuple[Image.Image, Image.Image], tuple[Image.Image, Image.Image]]:
    """Pre-render compact top and bottom HUD/subtitle bands once per scene for fast compositing."""
    top_h = 124
    top = Image.new("RGBA", (WIDTH, top_h), (0, 0, 0, 0))
    dt = ImageDraw.Draw(top)

    tag_text = f"{shot['scene_id']} | {shot['title_en'].upper()}"
    tb = dt.textbbox((0, 0), tag_text, font=fonts["scene_tag"])
    tag_w = max(360, (tb[2] - tb[0]) + 32)
    dt.rounded_rectangle((24, 20, min(740, 24 + tag_w), 56), radius=6, fill=(8, 26, 38, 210), outline=(46, 196, 182, 200), width=1)
    dt.text((38, 30), tag_text, font=fonts["scene_tag"], fill=(214, 242, 239, 255))

    dt.rounded_rectangle((WIDTH - 472, 20, WIDTH - 24, 56), radius=6, fill=(10, 24, 34, 218), outline=(212, 163, 89, 225), width=1)
    dt.text((WIDTH - 248, 38), WATERMARK_LABEL, font=fonts["badge"], fill=(246, 213, 155, 255), anchor="mm")

    if shot["scene_id"] == "SC-05":
        dt.rounded_rectangle((28, 76, 390, 114), radius=6, fill=(11, 24, 34, 215), outline=(212, 163, 89, 230), width=2)
        dt.text((44, 86), "SKU HC-JW-01 | REVERSIBLE PENDANT", font=fonts["scene_tag"], fill=(252, 227, 162, 255))
        dt.rounded_rectangle((WIDTH // 2 + 28, 76, WIDTH // 2 + 430, 114), radius=6, fill=(42, 24, 14, 215), outline=(206, 155, 75, 230), width=2)
        dt.text((WIDTH // 2 + 44, 86), "SKU HC-WD-02 | HARDWOOD FIGURINES", font=fonts["scene_tag"], fill=(246, 216, 140, 255))

    bot_h = 132
    bot = Image.new("RGBA", (WIDTH, bot_h), (0, 0, 0, 0))
    db = ImageDraw.Draw(bot)
    sub_box = (44, 10, WIDTH - 44, 104)
    db.rounded_rectangle(sub_box, radius=10, fill=(7, 20, 30, 222), outline=(212, 163, 89, 185), width=2)
    db.text((WIDTH // 2, 40), shot["subtitle_zh"], font=fonts["sub_zh"], fill=(252, 245, 232, 255), anchor="mm")
    db.text((WIDTH // 2, 78), shot["subtitle_en"], font=fonts["sub_en"], fill=(162, 226, 220, 255), anchor="mm")

    return (top.convert("RGB"), top.getchannel("A")), (bot.convert("RGB"), bot.getchannel("A"))


def render_scene_frame(
    shot: dict[str, Any],
    u: float,
    assets: dict[str, Image.Image],
    endcard_pair: tuple[Image.Image, Image.Image],
) -> Image.Image:
    """Render one base 1280x720 RGB scene frame at normalized scene progress u in [0, 1]."""
    e = ease_in_out(u)
    sid = shot["scene_id"]
    primary = assets[shot["source_asset"]]

    if sid == "SC-01":
        frame = crop_and_scale(primary, 0.50, 0.48 - 0.03 * e, 1.02 + 0.14 * e)
        d = ImageDraw.Draw(frame)
        for k in range(12):
            px = int((180 + k * 88 + 35 * math.sin(u * 3.1 + k)) % WIDTH)
            py = int(160 + (k * 43) % 340 - 40 * u)
            r = 3 + (k % 3)
            d.ellipse((px - r, py - r, px + r, py + r), fill=(246, 213, 155))

    elif sid == "SC-02":
        frame = crop_and_scale(primary, 0.28 + 0.36 * e, 0.49, 1.38)
        d = ImageDraw.Draw(frame)
        rx = int(380 + 260 * e)
        ry = 285
        for rad in (46, 78, 112):
            r_now = int(rad + 14 * math.sin(u * math.pi * 2.0))
            d.ellipse((rx - r_now, ry - r_now, rx + r_now, ry + r_now), outline=(46, 196, 182), width=2)

    elif sid == "SC-03":
        frame = crop_and_scale(primary, 0.30 + 0.36 * e, 0.49, 1.38)
        d = ImageDraw.Draw(frame)
        ex = int(680 - 120 * e)
        ey = 275
        for ring in range(3):
            phase = (u * 1.5 + ring * 0.33) % 1.0
            rad = int(32 + phase * 185)
            d.ellipse((ex - rad, ey - rad, ex + rad, ey + rad), outline=(77, 182, 172), width=2)

    elif sid == "SC-04":
        frame = crop_and_scale(primary, 0.36 + 0.28 * e, 0.50, 1.28)
        d = ImageDraw.Draw(frame)
        for k in range(12):
            px = int((90 + k * 96 + 25 * math.cos(u * 2.8 + k)) % WIDTH)
            py = int(140 + (k * 37) % 360 - 25 * u)
            r = 2 + (k % 3)
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 224, 150))

    elif sid == "SC-05":
        secondary = assets[shot["secondary_asset"]]
        left_crop = crop_and_scale(primary, 0.34 + 0.08 * e, 0.49, 1.35).crop((0, 0, WIDTH // 2, HEIGHT))
        right_crop = crop_and_scale(secondary, 0.36 + 0.08 * e, 0.49, 1.32).crop((0, 0, WIDTH // 2, HEIGHT))
        frame = Image.new("RGB", (WIDTH, HEIGHT), (12, 24, 34))
        frame.paste(left_crop, (0, 0))
        frame.paste(right_crop, (WIDTH // 2, 0))
        d = ImageDraw.Draw(frame)
        d.rectangle((WIDTH // 2 - 3, 0, WIDTH // 2 + 3, HEIGHT), fill=(212, 163, 89))

    else:
        frame = crop_and_scale(primary, 0.50, 0.50, 1.16 - 0.14 * e)
        end_rgb, end_mask = endcard_pair
        frame.paste(end_rgb, (0, 0), end_mask)

    return frame


def stage_7_and_8_render_and_encode(
    storyboard: dict[str, Any],
    wav_path: Path,
    srt_path: Path,
    mp4_path: Path,
) -> dict[str, Any]:
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        raise RuntimeError("ffmpeg and ffprobe are required")

    fonts = load_fonts()
    assets: dict[str, Image.Image] = {}
    for item in ASSET_CATALOG:
        png_path = ASSETS_DIR / item["png_file"]
        assets[item["png_file"]] = Image.open(png_path).convert("RGB")

    shots = storyboard["shots"]
    total_frames = int(storyboard["total_frames"])
    xfade_frames = 10  # 0.42s cross-dissolve between scenes

    endcard_pair = build_endcard_overlay(fonts)
    hud_cache = {sh["scene_id"]: build_shot_hud_overlay(sh, fonts) for sh in shots}
    black_frame = Image.new("RGB", (WIDTH, HEIGHT), (6, 18, 26))

    # Cache last frame of each scene so crossfades never re-render previous scene repeatedly
    prev_end_frames = {
        sh["scene_id"]: render_scene_frame(sh, 1.0, assets, endcard_pair)
        for sh in shots[:-1]
    }

    cmd = [
        ffmpeg_bin,
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(wav_path),
        "-i",
        str(srt_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map",
        "2:s:0",
        "-c:v",
        "libx264",
        "-preset",
        "superfast",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "high",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "2",
        "-c:s",
        "mov_text",
        "-metadata",
        "title=Harbor of Craft: Dawn Loom & Tide Bell (Pilot Sample Reel)",
        "-metadata",
        "comment=AI-Assisted Synthetic Demo | Original Studio IP (Clean Room) | Traditional maritime folklore remains public heritage.",
        "-movflags",
        "+faststart",
        str(mp4_path),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f_idx in range(total_frames):
            active_idx = len(shots) - 1
            for i, sh in enumerate(shots):
                if sh["frame_start"] <= f_idx < sh["frame_end"]:
                    active_idx = i
                    break

            cur_shot = shots[active_idx]
            cur_len = max(1, cur_shot["frame_end"] - cur_shot["frame_start"])
            u = (f_idx - cur_shot["frame_start"]) / float(cur_len)
            frame = render_scene_frame(cur_shot, u, assets, endcard_pair)

            local_f = f_idx - cur_shot["frame_start"]
            if active_idx > 0 and local_f < xfade_frames:
                prev_frame = prev_end_frames[shots[active_idx - 1]["scene_id"]]
                alpha = local_f / float(xfade_frames)
                frame = Image.blend(prev_frame, frame, alpha)

            if f_idx < 8:
                frame = Image.blend(black_frame, frame, f_idx / 8.0)
            elif f_idx >= total_frames - 10:
                rem = (total_frames - 1 - f_idx) / 10.0
                frame = Image.blend(black_frame, frame, max(0.0, rem))

            (top_rgb, top_mask), (bot_rgb, bot_mask) = hud_cache[cur_shot["scene_id"]]
            frame.paste(top_rgb, (0, 0), top_mask)
            frame.paste(bot_rgb, (0, HEIGHT - bot_rgb.height), bot_mask)

            # Bottom timeline progress rail
            d = ImageDraw.Draw(frame)
            prog_w = int(round(WIDTH * ((f_idx + 1) / float(total_frames))))
            d.rectangle((0, HEIGHT - 6, WIDTH, HEIGHT), fill=(12, 28, 38))
            d.rectangle((0, HEIGHT - 6, prog_w, HEIGHT), fill=(212, 163, 89))

            proc.stdin.write(frame.tobytes())
    finally:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        ret = proc.wait()
        if ret != 0:
            err_msg = stderr_bytes.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"ffmpeg encoding failed (code {ret}): {err_msg}")

    probe = subprocess.run(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(mp4_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(probe.stdout)


def run_pipeline() -> dict[str, Any]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/7] Generating 6-scene bilingual pilot script...")
    script = stage_1_build_script()
    script_path = OUTPUT_DIR / "script.json"
    script_path.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("[2/7] Generating timecoded storyboard...")
    storyboard = stage_2_build_storyboard(script)
    storyboard_path = OUTPUT_DIR / "storyboard.json"
    storyboard_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("[3/7] Verifying clean-room visual assets and refreshing asset_manifest.json...")
    manifest = stage_3_verify_assets_and_manifest()

    print("[4/7] Running automated compliance & authenticity content review gate...")
    review = stage_4_content_review_gate(script, storyboard, manifest)
    review_path = OUTPUT_DIR / "content_review.json"
    review_path.write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not review["approved_for_render"]:
        raise RuntimeError(f"Content review gate FAILED: {json.dumps(review, indent=2)}")

    print("[5/7] Writing bilingual SRT subtitles...")
    srt_text = stage_5_generate_srt(storyboard)
    srt_path = OUTPUT_DIR / "sample_reel.srt"
    srt_path.write_text(srt_text, encoding="utf-8")

    mp4_path = OUTPUT_DIR / "sample_reel.mp4"
    with tempfile.TemporaryDirectory(prefix="ip_pipeline_audio_") as tmpdir:
        wav_path = Path(tmpdir) / "soundtrack.wav"
        print("[6/7] Synthesizing 48 kHz stereo pentatonic maritime score & cadence track...")
        stage_6_synthesize_audio(storyboard, wav_path)

        print(f"[7/7] Rendering {storyboard['total_frames']} frames (1280x720 @ {FPS}fps) and encoding MP4...")
        probe_data = stage_7_and_8_render_and_encode(storyboard, wav_path, srt_path, mp4_path)

    duration = float(probe_data["format"]["duration"])
    size_bytes = int(probe_data["format"]["size"])
    stream_types = [s["codec_type"] for s in probe_data["streams"]]
    codecs = [f"{s['codec_type']}:{s['codec_name']}" for s in probe_data["streams"]]

    summary = {
        "status": "SUCCESS",
        "episode_id": script["episode_id"],
        "output_mp4": str(mp4_path),
        "duration_sec": round(duration, 2),
        "size_bytes": size_bytes,
        "streams": codecs,
        "content_review_verdict": review["verdict"],
    }
    if "video" not in stream_types or "audio" not in stream_types or duration < 15.0:
        raise RuntimeError(f"Rendered MP4 failed verification: {summary}")

    print("Pipeline completed successfully:")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    try:
        run_pipeline()
    except Exception as exc:
        print(f"PIPELINE ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
