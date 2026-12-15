#!/usr/bin/python3
"""Normaliseur : lit Nikto OpenVAS ou Nessus etmet dans un schema unifie."""
import sys
import json
import xml.etree.ElementTree as ET


# noisy Nikto check classes are false_positive-prone -> low_confidence.
# (classes bruyantes, sujettes aux faux positifs : confiance reduite)
NOISY_MARKERS = (
    "x-powered-by",
    "x-frame-options",
    "x-content-type-options",
    "clickjacking",
    "cookie",
    "etag",
    "inode",
    "allowed http methods",
    "trace method",
    "directory indexing",
    "appears to be outdated",
    "outdated javascript library",
)

# severity_map / map_severity : traduit le "threat" OpenVAS vers le
# vocabulaire de severity du schema, coherent avec le mapping Nikto.
THREAT_TO_SEVERITY = {
    "critical": "critical",
    "high": "high",
    "medium": "medium",
    "low": "low",
    "log": "info",
}

# Nessus donne une severity numerique 0-4 : on la traduit en mots du schema.
NESSUS_SEVERITY = {
    "0": "info",
    "1": "low",
    "2": "medium",
    "3": "high",
    "4": "critical",
}


def classify(description):
    """Deduit (severity, confidence) depuis la classe du test Nikto."""
    low = description.lower()
    for marker in NOISY_MARKERS:
        if marker in low:
            return "info", 0.2
    return "medium", 0.85


def extract_qod(tags):
    """Recupere le QoD (0-100) dans la chaine tags OpenVAS, sinon None."""
    if not tags:
        return None
    for part in tags.split("|"):
        if part.startswith("qod="):
            return int(part.split("=")[1])
    return None


def parse_nikto(root):
    """Parcourt le rapport Nikto et renvoie la liste des findings."""
    findings = []
    counter = 0
    for scan in root.iter("scandetails"):
        asset = scan.get("targethostname")
        for item in scan.iter("item"):
            counter += 1
            description = item.findtext("description")
            severity, confidence = classify(description)
            findings.append({
                "id": "F-NIK-%03d" % counter,
                "asset": asset,
                "source": "nikto",
                "severity": severity,
                "confidence": confidence,
                "description": description,
            })
    return findings


def parse_openvas(root):
    """Parcourt le rapport OpenVAS et renvoie la liste des findings."""
    findings = []
    counter = 0
    for result in root.iter("result"):
        counter += 1
        asset = result.findtext("host")
        description = result.findtext("description", default="").strip()

        threat = result.findtext("threat", default="")
        severity = THREAT_TO_SEVERITY.get(threat.lower(), "info")

        tags = None
        nvt = result.find("nvt")
        if nvt is not None:
            tags = nvt.findtext("tags")
        qod = extract_qod(tags)
        if qod is not None:
            confidence = qod / 100
        else:
            confidence = 0.5

        cve = []
        for ref in result.iter("ref"):
            if ref.get("type") == "cve":
                cve.append(ref.get("id"))

        findings.append({
            "id": "F-OV-%03d" % counter,
            "asset": asset,
            "source": "openvas",
            "severity": severity,
            "confidence": confidence,
            "cve": cve,
            "description": description,
        })
    return findings


def parse_nessus(root):
    """Parcourt le rapport Nessus et renvoie la liste des findings."""
    findings = []
    counter = 0
    for host in root.iter("ReportHost"):
        asset = host.get("name")
        for tag in host.iter("tag"):
            if tag.get("name") == "host-fqdn":
                asset = tag.text
        for item in host.iter("ReportItem"):
            counter += 1
            plugin_id = item.get("pluginID")
            severity = NESSUS_SEVERITY.get(item.get("severity"), "info")
            description = item.findtext("description", default="").strip()
            cve = []
            for node in item.iter("cve"):
                cve.append(node.text)
            findings.append({
                "id": "F-NES-%03d" % counter,
                "asset": asset,
                "source": "nessus",
                "source_id": plugin_id,
                "severity": severity,
                "confidence": 0.9,
                "cve": cve,
                "description": description,
            })
    return findings


root = ET.parse(sys.argv[1]).getroot()

if root.tag == "niktoscan":
    findings = parse_nikto(root)
elif root.tag == "report":
    findings = parse_openvas(root)
elif root.tag == "NessusClientData_v2":
    findings = parse_nessus(root)
else:
    findings = []

print(json.dumps(findings, indent=2))
