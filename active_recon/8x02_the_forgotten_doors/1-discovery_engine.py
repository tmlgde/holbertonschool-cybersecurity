#!/usr/bin/python3
"""1-discovery_engine.py - Moteur de decouverte de contenu.

Le serveur repond 200 + un corps meme pour des chemins inexistants (soft-404).
On modelise cette fausse page, puis on ne garde que les reponses qui cassent
sa signature.
"""

import sys
import random
import string
import requests
from bs4 import BeautifulSoup

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
WORDLIST = "wordlists/content-small.txt"


def fingerprint(text):
    """Empreinte lisible du corps : le titre de la page, en minuscules."""
    soup = BeautifulSoup(text, "html.parser")
    if soup.title:
        return soup.title.text.strip().lower()
    return ""


def fetch(url):
    """GET -> (statut, longueur, empreinte) ; None si echec reseau."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return resp.status_code, len(resp.text), fingerprint(resp.text)


def random_path():
    """Un chemin de 12 lettres au hasard : quasi certain d'etre inexistant."""
    return "".join(random.choices(string.ascii_lowercase, k=12))


def baseline(base):
    """Capture la signature du soft-404 en interrogeant des chemins bidons."""
    for _ in range(3):
        signature = fetch(base + "/" + random_path())
        if signature:
            return signature
    sys.exit("[!] cible injoignable")


def discover(base, signature):
    """Parcourt la wordlist, garde les reponses qui cassent la signature."""
    status0, len0, fp0 = signature
    with open(WORDLIST) as handle:
        for line in handle:
            word = line.strip()
            if not word:
                continue
            result = fetch(base + "/" + word)
            if not result:
                continue
            status, length, fp = result
            if fp != fp0 or status != status0:
                print("[+] /%s   %d len=%d  (breaks signature)"
                      % (word, status, length))


def main():
    """Modelise le soft-404 puis parcourt la wordlist."""
    base = sys.argv[1].rstrip("/")
    signature = baseline(base)
    status0, len0, fp0 = signature
    print('[*] soft-404 signature: %d len=%d fp="%s"' % (status0, len0, fp0))
    discover(base, signature)


if __name__ == "__main__":
    main()
