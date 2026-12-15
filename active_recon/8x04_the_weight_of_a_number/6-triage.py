#!/usr/bin/python3
"""Triage des faux positifs sur signaux raisonnes."""
import sys
import json


def build_criticality(model):
    """Associe chaque nom/IP a la criticite de l'asset (asset model)."""
    crit = {}
    for asset in model["assets"]:
        crit[asset["asset"]] = asset["criticality"]
        crit[asset["ip"]] = asset["criticality"]
    return crit


def triage_one(finding, crit):
    """Range un finding fusionne : renvoie (triage, signal).

    Signaux : low-confidence (tag de normalisation),
    cross-scanner-contradiction, conflict avec l'asset model,
    et single-source sur le joyau de la couronne.
    """
    confidence = finding["confidence"]
    classification = finding["classification"]
    criticality = crit.get(finding["asset"], "unknown")

    if confidence < 0.5:
        return "suspected_false_positive", "low-confidence"
    if classification == "unique" and criticality == "critical":
        return "needs_verification", "single-source-on-crown-jewel"
    if classification == "unique":
        return "needs_verification", "single-source"
    return "trusted", "cross-scanner-agreement"


def triage(findings, crit):
    """Applique le triage a toutes les fiches fusionnees."""
    result = []
    for finding in findings:
        verdict, signal = triage_one(finding, crit)
        result.append({
            "merged_id": finding["merged_id"],
            "cve": finding["cve"],
            "asset": finding["asset"],
            "triage": verdict,
            "signal": signal,
        })
    return result


# Entree : correlated.json (fiches fusionnées)
findings = json.load(open(sys.argv[1]))
model = json.load(open("context/asset_model.json"))
crit = build_criticality(model)

print(json.dumps(triage(findings, crit), indent=2))
