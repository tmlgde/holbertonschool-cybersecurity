# The Cartographer — Outil de reconnaissance modulaire

The Cartographer prend un domaine en entree et produit une **carte de surface
d'attaque** : un inventaire correle des hotes, services, certificats et
technologies exposes. Il est **modulaire** (chaque technique = un module) et
**hybride** (certaines techniques codees from scratch, d'autres deleguent a des
outils eprouves).

## Prerequis

- **OS** : Linux (teste sur Kali / Ubuntu 22.04).
- **Python** : >= 3.8.
- **Binaires externes dans le PATH** : `nmap` (scan de ports), `subfinder`
  (enumeration passive de sous-domaines).

## Installation (reproductible)

```bash
# 1) Binaires systeme (Debian / Ubuntu / Kali)
sudo apt update
sudo apt install -y nmap

# subfinder : via le paquet de la distro...
sudo apt install -y subfinder
# ...ou via Go si indisponible :
#   go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
#   export PATH="$PATH:$HOME/go/bin"

# 2) Verifier que les binaires sont bien dans le PATH
which nmap subfinder
nmap --version            # ex: Nmap version 7.94
subfinder -version        # ex: v2.6.x

# 3) Dependances Python (depuis recon_tool/)
cd recon_tool
pip install --break-system-packages -r requirements.txt
```

> Si `subfinder` est absent, l'outil **continue** quand meme : le module
> sous-domaines retombe sur sa seule wordlist (voir Transparence tierce).

## Execution

Toujours depuis le dossier `recon_tool/` (les imports `core.*`, `modules.*`,
`output.*` sont relatifs a ce dossier) :

```bash
cd recon_tool
chmod +x recon.py          # une seule fois

# Run complet : tous les modules -> carte de surface d'attaque + 3 flags
./recon.py --domain cartograph.example

# Un seul module (+ ses dependances) : affiche les flags de ce module
./recon.py --domain cartograph.example --module dns
```

### Exemple de sortie (run complet)

Les lignes `[INFO]` partent sur **stderr** (journal), les **flags** sur **stdout** :

```text
[INFO] module dns démarre
[INFO] dns: 2 IP, 1 NS, 2 SRV
[INFO] module subdomain démarre
[INFO] subdomain: 7 valides, wildcard=127.40.0.70
[INFO] module portscan démarre
[INFO] nmap scan: portal.cartograph.example
[INFO] module tls démarre
[INFO] module http démarre
api.cartograph.example:3000      <- flag 1 : asset le plus prioritaire
nginx/1.18.0                     <- flag 2 : techno la plus obsolete
5                                <- flag 3 : nombre d'assets correles
```

Un domaine qui ne resout pas sort proprement (code != 0, message sur stderr) :

```text
$ ./recon.py --domain nexistepas.invalid
Erreur : le domaine 'nexistepas.invalid' ne resout pas.
```

## Configuration

Il n'y a **pas de fichier de config externe** : la configuration se fait par
**attributs de classe** (ou argument CLI). Pour changer un reglage, on edite
l'attribut dans le fichier indique, puis on relance.

| Reglage | Ou | Defaut | Comment modifier |
|---|---|---|---|
| Domaine cible | argument CLI `--domain` | — | `--domain <cible>` |
| Perimetre (scope) | `ScopeGuard(domain)` dans `recon.py` | derive du domaine | automatique ; voir `core/scope.py` |
| Delai entre requetes HTTP | `self.rate_limit` dans `core/scope.py` | `1.0` s | editer la valeur |
| Flags nmap | liste d'args dans `PortscanModule._run_nmap` (`modules/portscan_module.py`) | `-sT -sV -T3 -p- --host-timeout 180s` | editer la liste |
| Seuil de confiance nmap | `PortscanModule.CONF_THRESHOLD` | `7` | editer l'attribut |
| User-agent / timeout / redirections HTTP | `USER_AGENT`, `TIMEOUT`, `MAX_REDIRECTS`, `WELL_KNOWN` dans `modules/http_fingerprint.py` | voir fichier | editer les attributs |
| Timeout / ports / marqueurs internes TLS | `TIMEOUT`, `TLS_PORTS`, `INTERNAL_MARKERS` dans `modules/tls_module.py` | voir fichier | editer les attributs |

## Artefacts de sortie

- **Quand** : generes uniquement lors d'un **run complet** (sans `--module`).
- **Ou** : dans le **repertoire courant** d'ou `recon.py` est lance
  (donc `recon_tool/` par defaut). Chemins par defaut `attack_surface.json` et
  `attack_surface.md` (parametrables : `write_map(state, json_path=..., md_path=...)`).

### `attack_surface.json` (machine-readable) — extrait

```json
{
  "count": 5,
  "assets": [
    {
      "asset": "api.cartograph.example",
      "hostnames": ["api.cartograph.example", "www.cartograph.example"],
      "network": {"ips": ["127.40.0.10", "127.40.0.20"]},
      "open_services": ["22/ssh 8.9p1", "443/http 1.18.0"],
      "versions": ["1.18.0", "8.9p1"],
      "tls": {"sans": ["internal-mgmt.cartograph.example"]},
      "technologies": {"server": "nginx/1.18.0", "framework": "Django/3.2.18"},
      "confidence": "confirmed"
    }
  ]
}
```

Chaque asset porte : hostname(s) ou IP, infos reseau, services ouverts avec
versions, SAN TLS, technologies, et un niveau de confiance.

### `attack_surface.md` (human-readable) — extrait

```text
# Carte de surface d'attaque

Total des assets : 5

## Top 5 des cibles prioritaires (justification par cible)

### 1. api.cartograph.example
- justification : api.cartograph.example expose 5 service(s) ouvert(s). ...
- reason (priorite) : score 23
```

## Architecture

Le projet separe le **coeur** (orchestration, etat, correlation), les **modules**
(les techniques) et la **sortie** (les artefacts).

### `core/` — le coeur

| Fichier | Role |
|---|---|
| `module_base.py` | Classe abstraite `ModuleBase` : le **contrat** de tout module (`name`, `dependencies`, `run(state)`). |
| `state.py` | `State` : l'**entrepot partage**. Stocke domaines, sous-domaines, hotes, services, certificats, technologies, et **deduplique**. |
| `orchestrator.py` | `Orchestrator` : enregistre les modules, calcule l'**ordre** (tri topologique + detection de cycle), lance le pipeline en **isolant les erreurs** (echec/timeout logge, le pipeline continue). |
| `scope.py` | `ScopeGuard` : le **perimetre** (in-scope ou non) ; porte le `rate_limit`. |
| `logger.py` | `Logger` : journal unifie (`info` / `error` / `blocked`) vers stderr. |
| `correlation.py` | `correlate(state)` : fusionne les trouvailles en **un record par asset**, recoupe par nom, IP et SAN. |

### `modules/` — les techniques

| Module | Type | Role |
|---|---|---|
| `dns_module.py` | from scratch | A/AAAA/NS/SOA/MX/TXT(SPF/DMARC)/CAA/SRV via `dnspython`. |
| `subdomain_module.py` | hybride | wordlist + permutations **+** `subfinder` ; detecte/filtre le wildcard DNS. |
| `portscan_module.py` | wrapper | `nmap` (connect scan + version), parse XML, confiance. |
| `http_fingerprint.py` | from scratch | Requetes HTTP maitrisees ; serveur / framework / langage. |
| `tls_module.py` | from scratch | Certificat X.509 (`ssl` + `cryptography`) : SAN, issuer, expiry, auto-signe. |

### `output/` — les artefacts

| Fichier | Role |
|---|---|
| `attack_surface.py` | `build_map` / `write_map` : etat correle -> `attack_surface.json` + `attack_surface.md`. |

### Racine

| Fichier | Role |
|---|---|
| `recon.py` | Point d'entree CLI. |
| `requirements.txt` | Dependances Python. |
| `tests/` | Tests unitaires. |

## Systeme de modules — ajouter un module

Tout module herite de `ModuleBase` et respecte 3 points :

```python
from core.module_base import ModuleBase


class MonModule(ModuleBase):
    name = "monmodule"            # nom unique (sert a --module)
    dependencies = ["dns"]        # modules a executer avant

    def run(self, state):
        # lire : state.subdomains, state.services, ...
        # respecter le scope : state.scope.check(cible)
        # ecrire : state.add_service(...), state.add_technology(...), ...
        ...
```

Puis on l'enregistre dans `recon.py` :

```python
MODULES = {
    ...
    "monmodule": MonModule,
}
```

L'orchestrateur place le module **apres ses dependances** (tri topologique) et lui
passe l'`state` partage (avec `state.scope` et `state.logger` injectes).

## Transparence tierce (third-party transparency)

### `nmap` (scan de ports)
- **Ce qu'il fait** : `nmap -sT -sV -T3 -p-` ouvre une connexion TCP complete sur
  **tous les ports**, puis interroge chaque port ouvert pour deviner service +
  version. `-T3` = timing poli. Sortie XML (`-oX -`).
- **Pourquoi l'integrer** : sa base de signatures de version (20+ ans) est
  irremplacable a la main.
- **Modes de defaillance** : scan long (timeout -> resultats partiels conserves) ;
  hotes filtres -> faux negatifs ; `-sV` peut mal identifier un service exotique.

### `subfinder` (sous-domaines passifs)
- **Ce qu'il fait** : agrege des sources passives (certificate transparency,
  moteurs) sans interroger directement la cible.
- **Pourquoi l'integrer** : acces et parsing des sources deja resolus/maintenus.
- **Modes de defaillance** : depend de sources externes ; binaire absent -> le
  module continue avec la wordlist seule.

Les sorties de ces outils sont **re-validees** (resolution, scope, filtre
wildcard) avant d'entrer dans l'etat : pas de confiance aveugle.

## Limites et risques residuels

- **Reconnaissance, pas exploitation** : l'outil cartographie, il n'attaque pas.
- **Depend de la resolution DNS** : domaine non resolvable -> sortie propre.
- **Enumeration non exhaustive** : wordlist + sources passives ; hotes sans trace
  publique potentiellement manques.
- **Confiance variable** : `confirmed` / `probable` refletent la corroboration.
- **Risques residuels tiers** : faux positifs/negatifs de `nmap`/`subfinder` hors
  controle de l'outil.
- **Scope strict** : hors-perimetre bloque et logge ; l'outil ne sort jamais du
  scope.
