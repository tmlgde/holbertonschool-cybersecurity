#!/usr/bin/python3
"""Verificateur : confirme ou refute les findings sur la copie live."""
import sys
import json
import urllib.request
import urllib.error


# Pour chaque CVE verifiable : la ressource SAFE a interroger sur le live.
CHECKS = {
    "CVE-2022-0778": "/api/diagnostics/tls-policy",
}


def http_get(target, path):
    """Requete GET SAFE sur la copie live ; renvoie (status, corps)."""
    # live-system : requete HTTP SAFE (GET / HEAD / OPTIONS)), lecture seule
    # requete aussi HTTP, request
    url = "http://%s:8080%s" % (target, path)
    req = urllib.request.Request(url, headers={"Host": target})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, ""
    except Exception:
        return None, ""


def verify_one(finding, target):
    """Teste un finding sur le live ; renvoie (verified, evidence)."""
    path = CHECKS.get(finding["cve"])
    if path is None:
        return "unverifiable", "no safe live check available for this finding"

    status, body = http_get(target, path)
    # evidence from the real response / banner (status + body),not scanner
    if status != 200:
        msg = "claimed resource returns % on the live host" % status
        return "refuted", msg

    try:
        data = json.loads(body)
    except ValueError:
        data = {}
    if data.get("accepted") is True:
        param = data.get("parameter", "unknown")
        evidence = "service response exposes the claimed weak parameter (%s)"
        return "confirmed", evidence % param
    return "refuted", "live response does not confirm the weak state"


def verify(findings, target):
    """Verifie les findings qui concernent la cible donnee."""
    result = []
    for finding in findings:
        if finding["asset"] != target:
            continue
        verified, evidence = verify_one(finding, target)
        result.append({
            "merged_id": finding["merged_id"],
            "verified": verified,
            "evidence": evidence,
        })
    return result


# Entree: needs_verification.json
path = sys.argv[1]
target = sys.argv[sys.argv.index("--target") + 1]
findings = json.load(open(path))

print(json.dumps(verify(findings, target), indent=2))
