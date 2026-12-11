#!/usr/bin/python3
"""8-cms_enum.py - Enumeration CMS (WordPress) : utilisateurs + plugin/version.

On enumere les utilisateurs via l'API REST, puis on orchestre la base de
vulnerabilites (reference/vulnerability_db.json) : pour chaque plugin connu, on
confirme par HTTP s'il est installe (readme present) et on epingle sa version
exacte depuis le 'Stable tag:'. Le parsing et le pinning sont ecrits a la main.
"""

import sys
import re
import json
import requests

UA = "Ridgeline-Recon/1.0"
TIMEOUT = 5
DB_PATH = "reference/vulnerability_db.json"


def enum_users(base):
    """Enumere les slugs d'utilisateurs via l'API REST WordPress."""
    try:
        resp = requests.get(base + "/wp-json/wp/v2/users",
                            headers={"User-Agent": UA}, timeout=TIMEOUT)
        data = resp.json()
    except (requests.RequestException, ValueError):
        return []
    return [u.get("slug") for u in data if u.get("slug")]


def load_db(path):
    """Charge la base de vulnerabilites (JSON) -> dict Python."""
    with open(path) as handle:
        return json.load(handle)


def pin_version(base, plugin):
    """Lit le readme.txt du plugin et epingle sa version (Stable tag)."""
    url = base + "/wp-content/plugins/" + plugin + "/readme.txt"
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    if resp.status_code != 200:
        return None
    match = re.search(r'Stable tag:\s*([0-9.]+)', resp.text)
    return match.group(1) if match else None


def find_plugin(base, db):
    """Parcourt la base ; confirme par HTTP le plugin installe + sa version."""
    for plugin in db.get("plugins", {}):
        version = pin_version(base, plugin)
        if version:
            return plugin, version
    return None, None


def main():
    """Enumere les utilisateurs et le plugin installe (+ version epinglee)."""
    base = sys.argv[1].rstrip("/")
    users = enum_users(base)
    db = load_db(DB_PATH)
    plugin, version = find_plugin(base, db)
    for user in users:
        print("[+] user    %s" % user)
    if plugin:
        print("[+] plugin  %s %s" % (plugin, version))


if __name__ == "__main__":
    main()
