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
    """Mappe la techno observee (en-tetes) vers ses extensions probables.

    On s'appuie sur un dict (extension_map) techno -> extensions, au lieu
    d'une seule liste aveugle universelle.
    """
    try:
        resp = requests.get(base, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return [".bak"]
    banner = (resp.headers.get("X-Powered-By", "") + " " +
              resp.headers.get("Server", "")).lower()
    extension_map = {
        "php": [".php", ".php.bak"],
        "asp": [".aspx", ".asp"],
        "node": [".js", ".json"],
        "nginx": [".conf"],
        "apache": [".htaccess"],
    }
    tech_extensions = [".bak", ".old", ".conf", ".txt"]
    for tech, exts in extension_map.items():
        if tech in banner:
            tech_extensions += exts
    return tech_extensions


def explore(base, path, signature, exts, depth, seen):
    """Explore un repertoire ; deduplique via le set 'seen' (chemins vus)."""
    if depth == 0:
        return
    with open(WORDLIST) as handle:
        for line in handle:
            word = line.strip()
            if not word:
                continue
            child = path + "/" + word
            if is_directory(base, child, signature):
                if child in seen:          # deja visite -> on saute (dedup)
                    continue
                seen.add(child)
                print("[+] %s/" % child)
                explore(base, child, signature, exts, depth - 1, seen)
            else:
                for ext in exts:
                    found = child + ext
                    if breaks(fetch(base + found), signature):
                        if found in seen:
                            continue
                        seen.add(found)
                        result = fetch(base + found)
                        print("[+] %s   %d len=%d"
                              % (found, result[0], result[1]))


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
    seen = set()
