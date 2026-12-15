#!/usr/bin/python3
"""Normaliseur : lit le rapport Nikto et le remet dans le schema unifie."""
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


def classify(description):
    """Deduit (severity, confidence) depuis la classe du test.

    Nikto n'a ni severite ni CVSS natifs : on infere depuis le texte.
    - classe bruyante -> info, confiance faible (0.2)
    - sinon (vrai finding) -> medium, confiance haute (0.85)
    """
    low = description.lower()
    for marker in NOISY_MARKERS:
        if marker in low:
            return "info", 0.2
    return "medium", 0.85


root = ET.parse(sys.argv[1]).getroot()

findings = []
counter = 0
for scan in root.iter("scandetails"):
    asset = scan.get("targethostname")
    for item in scan.iter("item"):
        counter += 1
        description = item.findtext("description")
        severity, confidence = classify(description)
        fiche = {
            "id": "F-NIK-%03d" % counter,
            "asset": asset,
            "source": "nikto",
            "severity": severity,
            "confidence": confidence,
            "description": description,
        }
        findings.append(fiche)

print(json.dumps(findings, indent=2))
