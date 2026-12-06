#!/usr/bin/env python3
"""RECORD-ROLES-COHERENCE-SCAN for OCOR-DEV-REM-0066. Ignores digest fields."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--outcome", required=True)
    args = parser.parse_args()
    record_path = Path(args.root) / "reports/assurance/OCOR-DEV-REM-0066-RCCAD/OCOR-DEV-REM-0066.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    compared = 0
    roles = record["roles"]
    implementers = record["implementers"]
    compared += 1
    if roles["implementers"] != implementers:
        errors.append("roles.implementers differ from implementers")
    providers = {item["provider"] for item in roles["implementers"]}
    excluded = set(roles["verifier_excluded_providers"])
    compared += len(providers) + len(excluded)
    missing = sorted(providers - excluded)
    if missing:
        errors.append(f"excluded providers miss implementers: {missing}")
    allowed = {("Grok Build", "grok-4.7", "xAI")}
    for item in roles["implementers"]:
        compared += 3
        if (item.get("agent"), item.get("model"), item.get("provider")) not in allowed:
            errors.append(f"implementer identity {item}")
    review = record["preventive_review"]
    role_reviewer = roles["preventive_reviewer"]
    for key in ("agent", "model", "provider", "reserve", "independence_limits"):
        compared += 1
        if review["reviewer"].get(key) != role_reviewer.get(key):
            errors.append(f"preventive reviewer {key} differs between review and roles")
    for key in ("request_id", "result"):
        compared += 1
        if review.get(key) != role_reviewer.get(key):
            errors.append(f"preventive review {key} differs between review and roles")
    reviewer_provider = review["reviewer"].get("provider")
    compared += 1
    if reviewer_provider not in excluded:
        errors.append(f"excluded providers miss preventive reviewer: {reviewer_provider}")
    limits = str(review["reviewer"].get("independence_limits") or "")
    compared += 1
    if not limits.startswith("Revisore di riserva"):
        errors.append("independence_limits is not the outcome citation")
    citation = review["reviewer"].get("independence_limits_citation")
    compared += 1
    if citation != role_reviewer.get("independence_limits_citation"):
        errors.append("independence_limits_citation differs")
    compared += 1
    if not str(citation).startswith("Quoted from "):
        errors.append("independence_limits_citation does not name its source")
    outcome = json.loads(Path(args.outcome).read_text(encoding="utf-8"))
    outcome_reviewer = outcome["reviewer"]
    mapped = {
        "agent": outcome_reviewer["process"],
        "model": outcome_reviewer["model"],
        "provider": outcome_reviewer["vendor"],
    }
    for key, value in mapped.items():
        compared += 1
        if review["reviewer"].get(key) != value:
            errors.append(f"preventive reviewer {key} differs from the outcome file")
    compared += 1
    if review["reviewer"].get("independence_limits") != outcome_reviewer.get("independence_limits"):
        errors.append("independence_limits differs from the outcome file")
    compared += 1
    if review.get("result") != outcome.get("verdict"):
        errors.append("result differs from the outcome verdict")
    compared += 1
    if review.get("reviewed_head") != outcome.get("head_sha"):
        errors.append("reviewed head differs from the outcome")
    compared += 1
    if record["pre_campaign_gate"]["head"] != review["reviewed_head"]:
        errors.append("pre-campaign gate head differs from the reviewed head")
    compared += 1
    if record["full_campaign"]["head"] != review["reviewed_head"]:
        errors.append("campaign head differs from the reviewed head")
    report = {
        "compared_fields": compared,
        "decision": "RECORD-ROLES-COHERENCE-SCAN (2026-11-09)",
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
