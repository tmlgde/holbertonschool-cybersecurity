"""Moteur de correlation : rassemble les fragments du meme asset en un record enrichi."""
import ipaddress


def _is_ip(token):
    """Dit si un token est une adresse IP (True) ou un nom (False)."""
    try:
        ipaddress.ip_address(token)
        return True
    except ValueError:
        return False


def _new_record():
    """Cree un enregistrement enrichi vide (toutes les dimensions d'un asset)."""
    return {
        "keys": set(),
        "hostnames": set(),
        "ips": set(),
        "ports": set(),
        "services": set(),
        "sans": set(),
        "fingerprint": {},
    }


def _absorb(dst, src):
    """Fusionne le fragment src DANS le fragment dst."""
    for champ in ("keys", "hostnames", "ips", "ports", "services", "sans"):
        dst[champ] |= src[champ]
    dst["fingerprint"].update(src["fingerprint"])


def _add_token(record, token):
    """Range un identifiant : IP -> ips, sinon -> hostnames ; et toujours dans keys."""
    if not token:
        return
    record["keys"].add(token)
    if _is_ip(token):
        record["ips"].add(token)
    else:
        record["hostnames"].add(token)


def _gather(state):
    """Transforme chaque trouvaille du state en un 'fragment' a correler."""
    fragments = []

    # 1) domaine racine (apex) : un fragment pour le nom cible
    for name in state.domains:
        frag = _new_record()
        _add_token(frag, name)
        fragments.append(frag)

    # 2) sous-domaines : le pont nom <-> IP
    for name, data in state.subdomains.items():
        frag = _new_record()
        _add_token(frag, name)
        _add_token(frag, data.get("ip", ""))
        fragments.append(frag)

    # 3) hosts : seulement si le nom est connu (sinon l'IP vient des sous-domaines)
    for ip, data in state.hosts.items():
        hostname = data.get("hostname", "")
        if not hostname:
            continue
        frag = _new_record()
        _add_token(frag, ip)
        _add_token(frag, hostname)
        fragments.append(frag)

    # 4) services : host(nom) + port (+ version)
    for (host, port), data in state.services.items():
        frag = _new_record()
        _add_token(frag, host)
        frag["ports"].add(port)
        libelle = port + "/" + data.get("service", "")
        version = data.get("version", "")
        if version:
            libelle = libelle + " " + version
        frag["services"].add(libelle)
        fragments.append(frag)

    # 5) certificats : hostname + SAN
    for cle, data in state.certificates.items():
        frag = _new_record()
        _add_token(frag, data.get("hostname", ""))
        for san in data.get("san", []):
            _add_token(frag, san)
            frag["sans"].add(san)
        fragments.append(frag)

    # 6) technologies : (host, tech) -> fingerprint
    for key, data in state.technologies.items():
        host, tech = key
        frag = _new_record()
        _add_token(frag, host)
        frag["fingerprint"][tech] = data.get("version", "")
        fragments.append(frag)

    return fragments


def correlate(state):
    """Fusionne les fragments qui se recoupent -> un record enrichi par asset."""
    assets = []
    for frag in _gather(state):
        matches = [a for a in assets if a["keys"] & frag["keys"]]
        if not matches:
            assets.append(frag)
            continue
        cible = matches[0]
        for autre in matches[1:]:
            _absorb(cible, autre)
            assets.remove(autre)
        _absorb(cible, frag)
    return assets
