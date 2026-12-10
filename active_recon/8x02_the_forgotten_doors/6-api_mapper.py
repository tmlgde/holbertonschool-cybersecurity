#!/usr/bin/python3
"""6-api_mapper.py - Mappeur d'API : routes soeurs, methodes, structure.

A partir de l'endpoint donne par le JS, on enumere les routes soeurs
(/api/v2/internal/<mot>), on garde les vraies (pas les leurres vides), on sonde
leurs methodes (Allow), et on tague 'undocumented' celles absentes du JS.
"""

import sys
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
WORDLIST = "wordlists/content-small.txt"
METHOD_ORDER = ["GET", "POST", "PUT", "PATCH", "DELETE"]
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def get_text(url):
    """GET -> le texte de la reponse ; '' si echec."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return ""
    return resp.text


def initial_scripts(base):
    """Les balises de script src de la page, en URLs absolues."""
    soup = BeautifulSoup(get_text(base), "html.parser")
    scripts = []
    for tag in soup.find_all("script"):
        src = tag.get("src")
        if src:
            scripts.append(urljoin(base, src))
    return scripts


def lazy_chunks(base, scripts):
    """Reconstruit les URLs des chunks lazy depuis le manifest webpack."""
    text = ""
    for url in scripts:
        text += get_text(url)
    chunks = []
    for cid, chash in re.findall(r'(\d+):"([^"]+)"', text):
        name = "/static/js/chunk." + cid + "." + chash + ".js"
        chunks.append(urljoin(base, name))
    return chunks


def js_endpoints(site_base):
    """Ensemble des endpoints /api/ nommes dans le JavaScript (documentes)."""
    scripts = initial_scripts(site_base)
    text = ""
    for url in scripts + lazy_chunks(site_base, scripts):
        text += get_text(url)
    return set(re.findall(r'''["'](/api/[A-Za-z0-9_./-]+)["']''', text))


def fetch_json(url):
    """GET -> (statut, objet JSON) ; (None, None) si echec ou pas du JSON."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None, None
    try:
        return resp.status_code, resp.json()
    except ValueError:
        return resp.status_code, None


def has_data(obj):
    """Vraie route = objet JSON avec une donnee non vide (sinon leurre)."""
    if not isinstance(obj, dict):
        return False
    for key, value in obj.items():
        if key in ("_links", "note"):
            continue
        if isinstance(value, list) and value:
            return True
        if isinstance(value, int) and value > 0:
            return True
        if isinstance(value, str) and value:
            return True
    return False


def methods_of(url):
    """Methodes 'metier' honorees par la route (en-tete Allow via OPTIONS)."""
    try:
        resp = requests.options(url, headers={"User-Agent": UA},
                               timeout=TIMEOUT)
    except requests.RequestException:
        return []
    present = set()
    for method in resp.headers.get("Allow", "").split(","):
        present.add(method.strip().upper())
    return [m for m in METHOD_ORDER if m in present]


def candidate_paths(api_base, documented):
    """Chemins /internal/<mot> (wordlist) + endpoints JS sous ce prefixe."""
    internal = urlparse(api_base).path + "/internal/"
    paths = set()
    with open(WORDLIST) as handle:
        for line in handle:
            word = line.strip()
            if word:
                paths.add(internal + word)
    for endpoint in documented:
        if endpoint.startswith(internal):
            paths.add(endpoint)
    return paths


def main():
    """Affiche les routes a methode d'ecriture ou undocumented."""
    api_base = sys.argv[1].rstrip("/")
    parsed = urlparse(api_base)
    site_base = parsed.scheme + "://" + parsed.netloc
    documented = js_endpoints(site_base)
    routes = {}
    for path in candidate_paths(api_base, documented):
        status, obj = fetch_json(site_base + path)
        if status == 200 and has_data(obj):
            routes[path] = methods_of(site_base + path)
    for path in sorted(routes):
        methods = routes[path]
        undocumented = path not in documented
        writable = any(m in WRITE_METHODS for m in methods)
        if writable or undocumented:
            line = "[+] %-30s %s" % (path, ", ".join(methods))
            if undocumented:
                line = line + "   (undocumented)"
            print(line)


if __name__ == "__main__":
    main()
