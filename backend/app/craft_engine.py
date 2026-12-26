"""Deterministic YAML-driven manufacturability & workshop equipment rule engine."""

from __future__ import annotations

from typing import Any

from app.config_loader import load_craft_rules, load_equipment_capabilities


def _compare(measured: Any, operator: str, threshold: Any) -> bool:
    if measured is None:
        return False
    if operator == "lt":
        return float(measured) < float(threshold)
    if operator == "lte":
        return float(measured) <= float(threshold)
    if operator == "gt":
        return float(measured) > float(threshold)
    if operator == "gte":
        return float(measured) >= float(threshold)
    if operator == "eq":
        return measured == threshold
    if operator == "neq":
        return measured != threshold
    if operator == "in":
        return isinstance(threshold, (list, tuple, set)) and measured in threshold
    if operator == "not_in":
        return isinstance(threshold, (list, tuple, set)) and measured not in threshold
    return False


def _compute_derived_metrics(specs: dict[str, Any]) -> dict[str, Any]:
    derived = dict(specs)
    wall = specs.get("wall_thickness_mm")
    relief = specs.get("chasing_relief_depth_mm")
    if wall is not None and relief is not None and float(wall) > 0:
        derived["chasing_depth_ratio"] = round(float(relief) / float(wall), 4)
    return derived


def _conditions_met(when_clauses: list[dict[str, Any]], values: dict[str, Any]) -> bool:
    for clause in when_clauses:
        field = clause["field"]
        if field not in values or values[field] is None:
            return False
        if not _compare(values[field], clause["operator"], clause["threshold"]):
            return False
    return True


def _format_message(template: str, measured: Any, values: dict[str, Any], limit: Any = None) -> str:
    ctx: dict[str, Any] = dict(values)
    ctx["measured"] = measured
    if isinstance(measured, float):
        ctx["measured_pct"] = round(measured * 100.0, 1)
    if limit is not None:
        ctx["limit"] = limit
    try:
        return template.format(**ctx)
    except (KeyError, ValueError):
        return template


def evaluate_manufacturability(
    industry_cluster: str,
    specs: dict[str, Any],
    studio_id: str | None = None,
) -> dict[str, Any]:
    """Evaluate a concept's physical craft parameters against YAML rules & studio equipment."""
    rules_doc = load_craft_rules(industry_cluster)
    equip_doc = load_equipment_capabilities()
    studios: dict[str, Any] = equip_doc.get("studios", {})

    resolved_studio_id = studio_id or rules_doc.get("default_studio_id")
    if resolved_studio_id not in studios:
        raise ValueError(
            f"Unknown studio_id '{resolved_studio_id}'. Available studios: {sorted(studios.keys())}"
        )
    studio = studios[resolved_studio_id]
    capabilities: dict[str, Any] = studio.get("capabilities", {})

    values = _compute_derived_metrics(specs)
    violations: list[dict[str, Any]] = []
    modifications: list[dict[str, Any]] = []
    equipment_checks: list[dict[str, Any]] = []

    # 1. Craft tolerance rules (first matching check per rule_id triggers)
    for rule in rules_doc.get("rules", []):
        rule_id = rule["rule_id"]
        rule_name = rule["name"]
        for check in rule.get("checks", []):
            when_clauses = check.get("when", [])
            if when_clauses and not _conditions_met(when_clauses, values):
                continue

            metric_key = check.get("computed") or check.get("field")
            if metric_key not in values or values[metric_key] is None:
                continue

            measured = values[metric_key]
            threshold = check["threshold"]
            if _compare(measured, check["operator"], threshold):
                severity = check["severity"]
                violations.append(
                    {
                        "rule_id": rule_id,
                        "rule_name": rule_name,
                        "category": rule.get("category", "craft_rule"),
                        "severity": severity,
                        "where": check["where"],
                        "reason": _format_message(check["reason"], measured, values, threshold),
                        "measured_value": measured,
                        "threshold": threshold,
                    }
                )
                modifications.append(
                    {
                        "rule_id": rule_id,
                        "priority": "required" if severity == "critical" else "recommended",
                        "where": check["where"],
                        "action": _format_message(check["modification"], measured, values, threshold),
                    }
                )
                break

    # 2. Workshop equipment capability checks
    for eq_rule in rules_doc.get("equipment_rules", []):
        rule_id = eq_rule["rule_id"]
        rule_name = eq_rule["name"]
        concept_field = eq_rule["concept_field"]
        equip_field = eq_rule["equipment_field"]
        operator = eq_rule["operator"]

        measured = values.get(concept_field)
        limit = capabilities.get(equip_field)

        if measured is None or limit is None:
            continue

        failed = False
        if operator == "requires_true":
            failed = bool(measured) and not bool(limit)
        else:
            failed = _compare(measured, operator, limit)

        equipment_checks.append(
            {
                "rule_id": rule_id,
                "rule_name": rule_name,
                "studio_id": resolved_studio_id,
                "studio_name": studio.get("display_name", resolved_studio_id),
                "concept_field": concept_field,
                "measured_value": measured,
                "equipment_limit": limit,
                "passed": not failed,
            }
        )

        if failed:
            severity = eq_rule["severity"]
            critical_flag = eq_rule.get("critical_when_false_field")
            if critical_flag and not bool(values.get(critical_flag, False)):
                severity = "critical"

            violations.append(
                {
                    "rule_id": rule_id,
                    "rule_name": rule_name,
                    "category": "equipment_capability",
                    "severity": severity,
                    "where": eq_rule["where"],
                    "reason": _format_message(eq_rule["reason"], measured, values, limit),
                    "measured_value": measured,
                    "threshold": limit,
                }
            )
            modifications.append(
                {
                    "rule_id": rule_id,
                    "priority": "required" if severity == "critical" else "recommended",
                    "where": eq_rule["where"],
                    "action": _format_message(eq_rule["modification"], measured, values, limit),
                }
            )

    # 3. Determine overall verdict
    severities = {v["severity"] for v in violations}
    if "critical" in severities:
        verdict = "not_manufacturable"
        summary = (
            f"Blocked by {sum(1 for v in violations if v['severity'] == 'critical')} critical "
            f"craft/equipment violation(s). Physical redesign required before workshop dispatch."
        )
    elif "major" in severities:
        verdict = "needs_revision"
        summary = (
            f"Conditionally feasible with {len(violations)} craft revision(s). "
            f"Apply recommended modifications and obtain artisan confirmation."
        )
    else:
        verdict = "manufacturable"
        summary = (
            f"Passes all {industry_cluster} YAML craft rules and {studio.get('display_name', resolved_studio_id)} "
            f"equipment checks. Ready for master artisan confirmation."
        )

    return {
        "industry_cluster": industry_cluster,
        "studio_id": resolved_studio_id,
        "studio_name": studio.get("display_name", resolved_studio_id),
        "verdict": verdict,
        "review_stage": "ai_preliminary",
        "summary": summary,
        "violations": violations,
        "modifications": modifications,
        "equipment_checks": equipment_checks,
        "disclaimer": (
            "Two-Tier Review Notice: This is an AI preliminary manufacturability "
            "assessment generated from YAML craft rules. Final production tooling "
            "must be confirmed by a qualified master artisan."
        ),
    }
