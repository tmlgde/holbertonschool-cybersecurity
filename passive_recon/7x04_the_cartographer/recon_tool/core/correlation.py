"""Moteur de corrélation : rassemble les fragments du même asset en un record enrichi."""
import ipaddress


def _is_ip(token):
    """Dit si un token est une adresse IP (True) ou un nom (False)."""
    try:
        ipaddress.ip_address(token)
        return True
    except ValueError:
        return False


def _new_record():
    """Crée un enregistrement enrichi vide (toutes les dimensions d'un asset)."""
    return {
        "keys": set(),         # tous les identifiants (noms + IPs + SAN) pour recouper
        "hostnames": set(),    # les noms de l'asset
        "ips": set(),          # ses adresses IP
        "ports": set(),        # ses ports ouverts
        "services": set(),     # ses services, en texte "port/nom"
        "sans": set(),         # les SAN de son certificat
        "fingerprint": {},     # serveur / framework identifiés
    }


def _absorb(dst, src):
    """Fusionne le fragment src DANS le fragment dst."""
    for champ in ("keys", "hostnames", "ips", "ports", "services", "sans"):
        dst[champ] |= src[champ]          # union des ensembles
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
    """Transforme chaque trouvaille du state en un 'fragment' à corréler."""
    fragments = []

    # 1) hosts : clé = IP, la donnée porte le nom résolu
    for ip, data in state.hosts.items():
        frag = _new_record()
        _add_token(frag, ip)
        _add_token(frag, data.get("hostname", ""))
        fragments.append(frag)

    # 2) services : clé = (host, port)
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

    # 3) certificats : la donnée porte le hostname + les SAN
    for cle, data in state.certificates.items():
        frag = _new_record()
        _add_token(frag, data.get("hostname", ""))
        for san in data.get("san", []):
            _add_token(frag, san)
            frag["sans"].add(san)
        fragments.append(frag)

    # 4) technologies : clé = (host, tech)
    for (host, tech), data in state.technologies.items():
        frag = _new_record()
        _add_token(frag, host)
        frag["fingerprint"][tech] = data.get("version", "")
        fragments.append(frag)

    return fragments

def correlate(state):
    """Fusionne les fragments qui se recoupent -> un record enrichi par asset."""
    assets = []
    for frag in _gather(state):
        # les assets déjà créés qui partagent AU MOINS un identifiant avec frag
        matches = [a for a in assets if a["keys"] & frag["keys"]]
        if not matches:
            assets.append(frag)          # aucun recoupement -> nouvel asset
            continue
        cible = matches[0]               # on fusionne tout dans le premier trouvé
        for autre in matches[1:]:        # si frag relie plusieurs assets, on les colle aussi
            _absorb(cible, autre)
            assets.remove(autre)
        _absorb(cible, frag)             # enfin on verse frag lui-même
    return assets
