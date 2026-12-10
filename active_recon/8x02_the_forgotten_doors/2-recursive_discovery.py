#!/usr/bin/python3
"""2-recursive_discovery.py - Decouverte de contenu recursive.

On etend le moteur de la tache 1 : il descend dans chaque repertoire confirme
(en emportant la signature du soft-404) et deduit les extensions a tester a
partir de la techno revelee par les en-tetes.
"""

import sys
import random
import string
import requests
from bs4 import BeautifulSoup

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
WORDLIST = "wordlists/content-small.txt"
DEPTH = 3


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


def breaks(result, signature):
    """True si la reponse casse la signature (= vrai contenu)."""
    if result is None:
        return False
    status, length, fp = result
    status0, len0, fp0 = signature
    return fp != fp0 or status != status0


def is_directory(base, path, signature):
    """Repertoire si, avec un / final, il casse la signature."""
    return breaks(fetch(base + path + "/"), signature)


def detect_extensions(base):
    """Choisit les extensions selon la techno revelee par les en-tetes."""
    try:
        resp = requests.get(base, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return [".bak"]
    powered = resp.headers.get("X-Powered-By", "").lower()
    server = resp.headers.get("Server", "").lower()
    exts = [".bak", ".old", ".conf", ".txt"]
    if "php" in powered or "php" in server:
        exts.append(".php")
    if "asp" in powered:
        exts.append(".aspx")
    return exts


def explore(base, path, signature, exts, depth):
    """Explore un repertoire : sous-dossiers (recursion) et fichiers."""
    if depth == 0:
        return
    with open(WORDLIST) as handle:
        for line in handle:
            word = line.strip()
            if not word:
                continue
            child = path + "/" + word
            if is_directory(base, child, signature):
                print("[+] %s/" % child)
                explore(base, child, signature, exts, depth - 1)
            else:
                for ext in exts:
                    result = fetch(base + child + ext)
                    if breaks(result, signature):
                        status, length, fp = result
                        print("[+] %s%s   %d len=%d"
                              % (child, ext, status, length))


def top_directories(base, signature):
    """Les repertoires confirmes au premier niveau (racine)."""
    dirs = []
    with open(WORDLIST) as handle:
        for line in handle:
            word = line.strip()
            if not word:
                continue
            path = "/" + word
            if is_directory(base, path, signature):
                dirs.append(path)
    return dirs


def main():
    """Modelise le soft-404, puis descend dans chaque repertoire confirme."""
    base = sys.argv[1].rstrip("/")
    signature = baseline(base)
    exts = detect_extensions(base)
    for topdir in top_directories(base, signature):
        explore(base, topdir, signature, exts, DEPTH)


if __name__ == "__main__":
    main()
