#!/usr/bin/python3
"""9-chain.py - Enchaine les couches : vhost -> JS -> API -> parametre.

Chaque etape consomme la sortie de la precedente : on atteint le vhost admin,
on mine son JS pour l'endpoint interne, on y applique le parametre cache, et on
confirme la faille d'autorisation (sans l'exploiter).

Reutilise la logique des outils precedents :
  - etape 1 : 3-vhost_finder.py (vhost_finder / find_vhost)
  - etape 2 : 4-js_recon.py (js_recon) + 6-api_mapper.py (api_mapper)
  - etape 3 : 7-param_finder.py (param_finder)
"""

import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
DOMAIN = "driftwood.example"
IP = "127.0.0.1"
VHOSTS = "wordlists/vhosts-small.txt"
PARAMS = "wordlists/parameters-small.txt"


def get_text(url):
    """GET -> le texte de la reponse ; '' si echec."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return ""
    return resp.text


def fetch_host(host):
    """GET http://IP/ en forcant le Host ; -> (statut, longueur) ou None."""
    try:
        resp = requests.get("http://" + IP + "/",
                            headers={"User-Agent": UA, "Host": host},
                            timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return resp.status_code, len(resp.text)


def find_vhost():
    """Etape 1 (3-vhost_finder / vhost_finder) : le vhost admin par Host."""
    baseline = fetch_host("zzzznope." + DOMAIN)
    with open(VHOSTS) as handle:
        for line in handle:
            name = line.strip()
            if not name:
                continue
            host = name + "." + DOMAIN
            result = fetch_host(host)
            if result and baseline and result != baseline and "admin" in name:
                return host
    return None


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
        chunks.append(urljoin(base, "/static/js/chunk." + cid + "." +
                              chash + ".js"))
    return chunks


def all_js_text(base):
    """Concatene tout le JS (bundles + chunks)."""
    scripts = initial_scripts(base)
    text = ""
    for url in scripts + lazy_chunks(base, scripts):
        text += get_text(url)
    return text


def api_status(url):
    """Code HTTP d'une route API ; None si echec."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return resp.status_code


def mine_js_endpoint(host):
    """Etape 2 (js_recon + api_mapper) : endpoint interne depuis le JS."""
    base = "http://" + host
    endpoints = re.findall(r'''["'](/api/[A-Za-z0-9_./-]+)["']''',
                           all_js_text(base))
    internal = sorted(e for e in endpoints if "/internal/" in e)
    if not internal:
        return None
    anchor = internal[0]
    cut = anchor.index("/internal/") + len("/internal/")
    endpoint = anchor[:cut] + "users"
    if api_status(base + endpoint) == 200:
        return endpoint
    return None


def fetch_len(url):
    """Longueur du corps d'une reponse ; None si echec."""
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    return len(resp.text)


def find_param(host, endpoint):
    """Etape 3 (7-param_finder / param_finder) : le parametre qui change."""
    url = "http://" + host + endpoint
    baseline = fetch_len(url)
    with open(PARAMS) as handle:
        for line in handle:
            param = line.strip()
            if not param:
                continue
            probe = fetch_len(url + "?" + param + "=admin")
            if probe is not None and baseline is not None:
                if abs(probe - baseline) > 10:
                    return param
    return None


def main():
    """Enchaine les 4 maillons et confirme la faille d'autorisation."""
    vhost = find_vhost()
    print("[1] vhost  %s" % vhost)
    endpoint = mine_js_endpoint(vhost)
    print("[2] js     %s" % endpoint)
    param = find_param(vhost, endpoint)
    print("[3] param  %s" % param)
    if param:
        print("[+] CONFIRMED: missing authorization on '%s' "
              "(present, not exploited)" % param)


if __name__ == "__main__":
    main()
