#!/usr/bin/python3
"""Moteur de correlation : fusionne les findings de meme faille."""
import sys
import json
import re


CVE_RE = re.compile(r"CVE-\d{4}-\d{4,7}")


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


def correlate(findings, asset_map):
    """Groupe par (CVE, hote canonique) ; renvoie les findings fusionnes."""
    groups = {}
    for finding in findings:
        canon = asset_map.get(finding["asset"], finding["asset"])
        # match par CVE, hote: meme flaw et meme service, pas par titre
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
        sources = []
        for member in group["members"]:
            if member["source"] not in sources:
                sources.append(member["source"])
        merged.append({
            "merged_id": "V-%04d" % counter,
            "cve": group["cve"],
            "asset": group["asset"],
            "sources": sorted(sources),
        })
    return merged


# Entrée: normalized.json (le resultat des 3 scans d'un coup)
findings = json.load(open(sys.argv[1]))
model = json.load(open("context/asset_model.json"))
asset_map = build_asset_map(model)

print(json.dumps(correlate(findings, asset_map), indent=2))
