#!/usr/bin/python3
"""5-js_triage.py - Tri des references JS : signal interne vivant vs bruit.

On collecte tout le JS, on extrait hosts et endpoints, on separe l'interne
(*.driftwood.example) du bruit external, et on sonde la vie : un host interne
vivant est le signal ; une route qui repond 410 est un fossile, pas une trouvaille.
"""

import sys
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
DOMAIN = "driftwood.example"


def get_text(url):
    """GET -> le texte de la reponse ; '' si echec."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return ""
    return resp.text


def initial_scripts(base):
    """Les balises de script src de la page, resolues en URLs absolues."""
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


def all_js_text(base):
    """Concatene le texte de tous les assets JS (bundles + chunks)."""
    scripts = initial_scripts(base)
    text = ""
    for url in scripts + lazy_chunks(base, scripts):
        text += get_text(url)
    return text


def extract_references(text):
    """Separe les hostnames et les endpoints references dans le JS."""
    urls = re.findall(r'https?://([A-Za-z0-9.-]+)', text)
    bare = re.findall(r'[a-z0-9-]+\.driftwood\.example', text)
    hosts = set(urls) | set(bare)
    endpoints = set(re.findall(r'''["'](/api/[A-Za-z0-9_./-]+)["']''', text))
    return hosts, endpoints


def is_internal(host):
    """Interne = se termine par .driftwood.example (pas juste contenir le mot)."""
    return host == DOMAIN or host.endswith("." + DOMAIN)


def is_external(host):
    """External = host tiers / bruit : cdn, analytics, sentry, maps, etc."""
    return not is_internal(host)


def status_of(url):
    """Code HTTP d'une URL ; None si injoignable."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return resp.status_code


def main():
    """Trie les references : hosts internes vivants en haut, fossiles ensuite."""
    base = sys.argv[1].rstrip("/")
    base_host = urlparse(base).hostname
    hosts, endpoints = extract_references(all_js_text(base))
    for host in sorted(hosts):
        if is_external(host) or host == base_host:
            continue
        code = status_of("http://" + host + "/")
        if code and code < 400:
            print("[live]  %s" % host)
    for endpoint in sorted(endpoints):
        if status_of(base + endpoint) == 410:
            print("[dead]  %s   410 gone" % endpoint)


if __name__ == "__main__":
    main()
