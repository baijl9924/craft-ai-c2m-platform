"""Dynamic YAML/JSON configuration loader for non-programmer editable rules & industry profiles."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import yaml

# Resolve repository root: .../craft-ai-c2m-platform
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = Path(os.environ.get("CRAFT_PLATFORM_ROOT", BACKEND_DIR.parent)).resolve()
CONFIG_DIR = REPO_ROOT / "config"
CRAFT_RULES_DIR = CONFIG_DIR / "craft_rules"
INDUSTRIES_DIR = CONFIG_DIR / "industries"
LICENSING_DIR = CONFIG_DIR / "licensing"
IP_PIPELINE_DIR = REPO_ROOT / "ip_pipeline"
FRONTEND_DIST_DIR = REPO_ROOT / "frontend" / "dist"


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data if isinstance(data, dict) else {}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}


def load_licensing_policy() -> dict[str, Any]:
    """Load mandatory licensing sources and usage scopes from YAML."""
    return _load_yaml(LICENSING_DIR / "allowed_scopes.yaml")


def load_equipment_capabilities() -> dict[str, Any]:
    """Load anonymized studio/workshop equipment capabilities from YAML."""
    return _load_yaml(CRAFT_RULES_DIR / "equipment_capabilities.yaml")


def load_craft_rules(industry_cluster: str | None = None) -> dict[str, Any]:
    """Load YAML craft rules either for one cluster or all available rule files."""
    mapping = {
        "gold_jewelry": CRAFT_RULES_DIR / "jewelry_rules.yaml",
        "hardwood_furniture": CRAFT_RULES_DIR / "hardwood_rules.yaml",
    }
    if industry_cluster is not None:
        if industry_cluster not in mapping:
            # Scan any custom *_rules.yaml matching industry_cluster dynamically
            for path in sorted(CRAFT_RULES_DIR.glob("*_rules.yaml")):
                doc = _load_yaml(path)
                if doc.get("industry_cluster") == industry_cluster:
                    return doc
            raise KeyError(f"Unsupported craft rule industry cluster: {industry_cluster}")
        return _load_yaml(mapping[industry_cluster])

    all_rules: dict[str, Any] = {}
    for path in sorted(CRAFT_RULES_DIR.glob("*_rules.yaml")):
        doc = _load_yaml(path)
        cluster = doc.get("industry_cluster")
        if cluster:
            all_rules[cluster] = doc
    return all_rules


def load_benchmark_concepts() -> dict[str, Any]:
    """Load the 10 benchmark craft concepts JSON for manufacturability validation."""
    return _load_json(CRAFT_RULES_DIR / "benchmark_10_concepts.json")


def load_all_industries() -> dict[str, dict[str, Any]]:
    """Dynamically load every industry YAML profile in config/industries/."""
    industries: dict[str, dict[str, Any]] = {}
    if not INDUSTRIES_DIR.exists():
        return industries
    for path in sorted(INDUSTRIES_DIR.glob("*.yaml")):
        doc = _load_yaml(path)
        industry_id = doc.get("industry_id") or path.stem
        doc["industry_id"] = industry_id
        try:
            doc["_config_file"] = str(path.relative_to(REPO_ROOT))
        except ValueError:
            doc["_config_file"] = str(path)
        industries[industry_id] = doc
    return industries


def load_industry_config(industry_id: str) -> dict[str, Any] | None:
    """Load a single industry profile dynamically by industry_id."""
    industries = load_all_industries()
    return industries.get(industry_id)
