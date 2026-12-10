#!/usr/bin/python3
"""3-vhost_finder.py - Detecteur de virtual hosts par differentiel.

Sur une infra partagee, une seule IP sert plusieurs sites ; le serveur choisit
lequel via Host. Un nom inconnu recoit la page par defaut (catch-all).
On modelise cette baseline, puis on garde les noms dont la reponse differe.
"""

import sys
import random
import string
import requests

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
WORDLIST = "wordlists/vhosts-small.txt"


def fetch(ip, host):
    """GET http://IP/ en forcant l'en-tete Host ; -> (statut, longueur)."""
    try:
        resp = requests.get("http://" + ip + "/",
                            headers={"User-Agent": UA, "Host": host},
                            timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return resp.status_code, len(resp.text)


def random_host(domain):
    """Un sous-domaine bidon que le serveur n'a jamais entendu."""
    label = "".join(random.choices(string.ascii_lowercase, k=12))
    return label + "." + domain


def baseline(ip, domain):
    """Capture la page catch-all : la reponse a un nom jamais entendu."""
    for _ in range(3):
        result = fetch(ip, random_host(domain))
        if result:
            return result
    sys.exit("[!] cible injoignable")


def find_vhosts(ip, domain, signature):
    """Fuzz le Host ; affiche les vhosts dont la reponse differe de la base."""
    status0, len0 = signature
    with open(WORDLIST) as handle:
        for line in handle:
            word = line.strip()
            if not word:
                continue
            host = word + "." + domain
            result = fetch(ip, host)
            if not result:
                continue
            status, length = result
            if length != len0 or status != status0:
                print("[+] %s   %d len=%d   (differs from baseline)"
                      % (host, status, length))


def main():
    """Modelise le catch-all, puis fuzz la wordlist de vhosts."""
    domain = sys.argv[1]
    ip = sys.argv[2]
    signature = baseline(ip, domain)
    status0, len0 = signature
    print("[*] baseline: %d len=%d" % (status0, len0))
    find_vhosts(ip, domain, signature)


if __name__ == "__main__":
    main()
