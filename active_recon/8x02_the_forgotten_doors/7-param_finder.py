#!/usr/bin/python3
"""7-param_finder.py - Detecteur de parametre cache par changement de comportement.

On etablit une baseline (endpoint sans parametre), puis on fuzz des noms de
parametres (?param=valeur) : un parametre HONORE change la reponse, un parametre
IGNORE ne change rien. On confirme, on n'exploite pas.
"""

import sys
import requests

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
WORDLIST = "wordlists/parameters-small.txt"
PROBE = "admin"       # valeur de test envoyee pour chaque parametre
THRESHOLD = 10        # ecart de longueur mini pour parler de "changement"


def fetch(url):
    """GET -> (statut, longueur du corps) ; None si echec reseau."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return resp.status_code, len(resp.text)


def main():
    """Baseline sans parametre, puis fuzz : signale les parametres honores."""
    url = sys.argv[1].rstrip("/")
    base = fetch(url)
    if not base:
        sys.exit("[!] endpoint injoignable")
    status0, len0 = base
    print("[*] baseline: %d len=%d" % (status0, len0))
    with open(WORDLIST) as handle:
        for line in handle:
            param = line.strip()
            if not param:
                continue
            probe = fetch(url + "?" + param + "=" + PROBE)
            if not probe:
                continue
            status, length = probe
            if status != status0 or abs(length - len0) > THRESHOLD:
                print("[+] param '%s'   %d len=%d   (behavior change, honored)"
                      % (param, status, length))


if __name__ == "__main__":
    main()
