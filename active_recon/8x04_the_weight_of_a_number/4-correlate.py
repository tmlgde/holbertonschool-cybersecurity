#!/usr/bin/python3
"""Moteur de correlation : fusionne les findings de meme faille."""
import sys
import json
import re


CVE_RE = re.compile(r"CVE-\d{4}-\d{4,7}")
SEV_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def build_asset_map(model):
    """Associe chaque nom ET chaque IP au nom canonique de l'asset."""
    mapping = {}
    for asset in model["assets"]:
        canon = asset["asset"]
        mapping[asset["asset"]] = canon
        mapping[asset["ip"]] = canon
    return mapping


def get_cves(finding):
    """CVE du finding : champ cve, sinon extrait de la description."""
    cves = list(finding.get("cve", []))
    if not cves:
        cves = CVE_RE.findall(finding.get("description", ""))
    return cves


def max_severity(members):
    """Severite la plus elevee parmi les membres d'un groupe."""
    best = "info"
    for member in members:
        if SEV_RANK[member["severity"]] > SEV_RANK[best]:
            best = member["severity"]
    return best

def max_confidence(members):
    """Memem fonctionnement que severity mais pour la confidence"""
    best = 0.0
    for member in members:
        if member["confidence"] > best:
            best = member["confidence"]
    return best


def correlate(findings, asset_map):
    """Groupe par (CVE, hote canonique) ; renvoie les findings fusionnes."""
    groups = dict()
    for finding in findings:
        canon = asset_map.get(finding["asset"], finding["asset"])
        # match par (CVE, hote) : meme flaw et meme service, pas par titre
        cves = get_cves(finding)
        if cves:
            key = (cves[0], canon)
            cve = cves[0]
        else:
            key = (finding["id"], canon)
            cve = None
        if key not in groups:
            groups[key] = {"cve": cve, "asset": canon, "members": []}
        groups[key]["members"].append(finding)

    merged = []
    counter = 0
    for group in groups.values():
        counter += 1
        sources = sorted(set(m["source"] for m in group["members"]))
        severity = max_severity(group["members"])

        # agreed = plusieurs scanners ; unique = un seul.
        # (contested = accord partiel / contradiction entre scanners.)
        if len(sources) > 1:
            classification = "agreed"
        else:
            classification = "unique"

        entry = {
            "merged_id": "V-%04d" % counter,
            "cve": group["cve"],
            "asset": group["asset"],
            "sources": sources,
            "classification": classification,
            "confidence": max_confidence(group["members"]),
        }

        # coverage gap : un VRAI vuln (CVE + grave) que SEUL un scanner a vu
        gap = (classification == "unique" and group["cve"] is not None
               and SEV_RANK[severity] >= 3)
        if gap:
            entry["coverage_gap"] = True

        merged.append(entry)
    return merged


# Entree : normalized.json (findings des 3 scanners reunis).
findings = json.load(open(sys.argv[1]))
model = json.load(open("context/asset_model.json"))
asset_map = build_asset_map(model)

print(json.dumps(correlate(findings, asset_map), indent=2))
