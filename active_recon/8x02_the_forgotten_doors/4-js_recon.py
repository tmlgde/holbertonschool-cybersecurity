#!/usr/bin/python3
"""4-js_recon.py - Analyseur de JavaScript (endpoints + secrets).

On recupere tous les assets JS (bundles eager + chunks lazy reconstruits depuis
le manifest webpack), on extrait les endpoints selon plusieurs motifs et les
cles AWS, on deduplique, et on signale le chunk lazy qui fait fuiter une cle.
"""

import sys
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5

ENDPOINT_PATTERNS = [
        # motif 1: chemin absolu "/api/..." (absolute paths)
    r'''['"](/[A-Za-z0-9_./-]+)['"]''',
        # motif 2: appels fetch(...) et axios.get(...)
    r'''(?:fetch|axios\.\w+)\(\s*['"]([^'"]+)['"]''',
        # motif 3: routes templatees (templates) avec ${...} en backticks
    r'''`(/[^`]*\$\{[^`]*\}[^`]*)`''',
]


def get_text(url):
    """GET -> le texte (HTML ou JS) de la reponse ; '' si echec."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return ""
    return resp.text


def initial_scripts(base):
    """Les script src de la page, resolus en URLs absolues."""
    soup = BeautifulSoup(get_text(base), "html.parser")
    scripts = []
    for tag in soup.find_all("script"):
        src = tag.get("src")
        if src:
            scripts.append(urljoin(base, src))
    return scripts


def lazy_chunks(base, scripts):
    """Depuis les bundles initiaux, reconstruit les URLs des chunks lazy."""
    text = ""
    for url in scripts:
        text += get_text(url)
    chunks = []
    for cid, chash in re.findall(r'(\d+):"([^"]+)"', text):
        name = "/static/js/chunk." + cid + "." + chash + ".js"
        chunks.append((cid, urljoin(base, name)))
    return chunks


def extract_endpoints(text):
    """Extrait les endpoints (plusieurs motifs), dedupliques dans un set."""
    found = set()
    for pattern in ENDPOINT_PATTERNS:
        for match in re.findall(pattern, text):
            if match.startswith("/"):
                found.add(match)
    return found


def extract_keys(text):
    """Extrait les cles AWS : AKIA suivi de 16 caracteres majuscules/chiffres."""
    return set(re.findall(r"AKIA[0-9A-Z]{16}", text))


def gather_assets(base):
    """Liste (label, lazy, url) de tous les JS : bundles eager + chunks lazy."""
    scripts = initial_scripts(base)
    assets = []
    for url in scripts:
        assets.append(("eager", False, url))
    for cid, url in lazy_chunks(base, scripts):
        assets.append(("chunk " + cid, True, url))
    return assets


def main():
    """Telecharge tous les assets ; signale le chunk lazy qui fuite une cle."""
    base = sys.argv[1].rstrip("/")
    assets = gather_assets(base)
    eager_endpoints = set()
    analyzed = []
    for label, lazy, url in assets:
        text = get_text(url)
        endpoints = extract_endpoints(text)
        keys = extract_keys(text)
        analyzed.append((label, lazy, endpoints, keys))
        if not lazy:
            eager_endpoints |= endpoints
    for label, lazy, endpoints, keys in analyzed:
        if not lazy or not keys:
            continue
        for endpoint in sorted(endpoints):
            if endpoint not in eager_endpoints:
                print("[+] endpoint  %s    (%s, lazy)" % (endpoint, label))
        for key in sorted(keys):
            print("[+] key       %s           (hardcoded in %s)"
                  % (key, label))


if __name__ == "__main__":
    main()
