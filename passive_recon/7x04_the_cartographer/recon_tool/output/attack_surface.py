"""Generateur de carte de surface d'attaque : etat correle -> JSON + resume Markdown."""
import json

from core.correlation import correlate


def _asset_to_dict(asset):
    """Convertit un record correle en dict serialisable (sets -> listes triees)."""
    hostnames = sorted(asset["hostnames"])
    ips = sorted(asset["ips"])
    services = sorted(asset["services"])

    # Identifiant principal : un nom si on en a un, sinon une IP.
    principal = hostnames[0] if hostnames else (ips[0] if ips else "")

    # Versions extraites des services (ce qui suit l'espace dans "443/https nginx/1.24").
    versions = sorted(svc.split(" ", 1)[1] for svc in services if " " in svc)

    # Confiance par corroboration : combien de dimensions confirment l'asset ?
    dimensions = 0
    if ips:
        dimensions += 1
    if asset["ports"]:
        dimensions += 1
    if asset["sans"]:
        dimensions += 1
    if asset["fingerprint"]:
        dimensions += 1
    confidence = "confirmed" if dimensions >= 2 else "probable"

    return {
        "asset": principal,
        "hostnames": hostnames,
        "network": {"ips": ips},
        "open_services": services,
        "versions": versions,
        "tls": {"sans": sorted(asset["sans"])},
        "technologies": asset["fingerprint"],
        "confidence": confidence,
    }


def _priority_score(record):
    """Score de priorite : plus l'asset expose de surface, plus il monte."""
    score = 0
    score += len(record["open_services"]) * 2
    score += len(record["tls"]["sans"])
    score += len(record["technologies"]) * 2

    for svc in record["open_services"]:
        port = svc.split("/")[0]
        if port not in ("80", "443", "22", "25", "53"):
            score += 3

    if record["confidence"] == "confirmed":
        score += 1

    return score


def _justify(record):
    """Redige la justification (reason) expliquant pourquoi cet asset est prioritaire."""
    nb_services = len(record["open_services"])
    nb_sans = len(record["tls"]["sans"])

    phrases = []
    phrases.append(record["asset"] + " expose " + str(nb_services) + " service(s) ouvert(s)")
    if record["technologies"]:
        technos = ", ".join(record["technologies"].keys())
        phrases.append("technologies identifiees : " + technos)
    if nb_sans:
        phrases.append(str(nb_sans) + " nom(s) dans le certificat (fuite potentielle)")
    phrases.append("confiance : " + record["confidence"])

    return ". ".join(phrases) + "."


def build_map(state):
    """Produit les 2 artefacts depuis l'etat correle : (donnees JSON, texte Markdown)."""
    records = [_asset_to_dict(a) for a in correlate(state)]
    records.sort(key=_priority_score, reverse=True)

    data = {
        "count": len(records),
        "assets": records,
    }

    lignes = ["# Carte de surface d'attaque", ""]
    lignes.append("Total des assets : " + str(len(records)))
    lignes.append("")
    lignes.append("## Top 5 des cibles prioritaires (justification par cible)")
    lignes.append("")
    if not records:
        # Edge case: empty correlated state -> if no asset, a valid empty map
        lignes.append("_Aucun asset correle (empty attack surface map)._")
    for i, record in enumerate(records[:5], start=1):
        lignes.append("### " + str(i) + ". " + record["asset"])
        lignes.append("- justification : " + _justify(record))
        lignes.append("- reason (priorite) : score " + str(_priority_score(record)))
        lignes.append("")
    markdown = "\n".join(lignes)

    return data, markdown


def write_map(state, json_path="attack_surface.json", md_path="attack_surface.md"):
    """Ecrit les 2 artefacts sur disque."""
    data, markdown = build_map(state)
    with open(json_path, "w") as f:
        json.dump(data, f, indent=2)
    with open(md_path, "w") as f:
        f.write(markdown)
    return data, markdown
