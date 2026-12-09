#!/usr/bin/env python3
"""10-correlate.py - Tache 10 : correlation SMB / SNMP / LDAP.

On NE re-scanne pas : on relit nos propres findings (fichiers normalises sous
findings/, issus des taches 1-9), on matche la meme entite vue par les trois
protocoles, on deduplique, et on imprime LE fait qu'aucun protocole ne donnait
seul.
"""

import sys
import glob


# --- 1) Ingestion : un fichier "cle: valeur" -> un enregistrement ----------
def parse_file(path):
    """Lit un fichier de findings et renvoie un dict normalise."""
    record = {}
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or ":" not in line:
                    continue                 # ligne vide ou malformee -> ignoree
                key, value = line.split(":", 1)
                record[key.strip().lower()] = value.strip()
    except OSError:
        return {}                            # fichier manquant -> ignore
    return record


def normalize_account(name):
    """CARMICHAEL\\svc_backup -> svc_backup (sans domaine, minuscule)."""
    if not name:
        return ""
    return name.split("\\")[-1].strip().lower()


# --- 2) Correlation : regrouper la meme entite entre protocoles ------------
def correlate(records):
    """account -> {protocols, group, passwords} agrege et dedupe."""
    entities = {}
    for rec in records:
        account = normalize_account(rec.get("account", ""))
        if not account:
            continue
        info = entities.setdefault(
            account,
            {"protocols": set(), "group": None, "passwords": set()},
        )
        proto = rec.get("protocol", "").strip().upper()
        if proto:
            info["protocols"].add(proto)
        if rec.get("group"):
            info["group"] = rec["group"]
        if rec.get("password"):
            info["passwords"].add(rec["password"])
    return entities


# --- 3) Le fait consolide ---------------------------------------------------
def consolidated_fact(entities):
    """Construit la phrase pour l'entite vue par SMB + SNMP + LDAP."""
    order = {"SMB": 0, "SNMP": 1, "LDAP": 2}
    for account, info in entities.items():
        protos = sorted(info["protocols"], key=lambda p: order.get(p, 99))
        if len(protos) >= 3 and info["group"] and info["passwords"]:
            phrase = ", ".join(protos[:-1]) + " and " + protos[-1]
            return (
                "{0} holds {1} membership and one cleartext password "
                "reused across {2}".format(account, info["group"], phrase)
            )
    return None


def main():
    """Lit les findings (arguments, sinon findings/*.txt) et imprime le fait."""
    paths = sys.argv[1:] or sorted(glob.glob("findings/*.txt"))
    records = [parse_file(path) for path in paths]
    fact = consolidated_fact(correlate(records))
    if fact:
        print(fact)
    else:
        print("No correlation found", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
