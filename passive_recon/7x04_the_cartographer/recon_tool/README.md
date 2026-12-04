The Cartographer — Outil de reconnaissance modulaire

The Cartographer prend un domaine en entrée et produit une carte de surface d'attaque : un inventaire corrélé des hôtes, services, certificats et technologies exposés. Conçu pour la phase de reconnaissance d'un engagement, il est modulaire (chaque technique = un module) et hybride (certaines techniques codées from scratch, d'autres délèguent à des outils éprouvés).

Démarrage rapide
bash
# Run complet (tous les modules -> carte de surface d'attaque)
./recon.py --domain example.com

# Un seul module
./recon.py --domain example.com --module dns

Dépendances : Python 3, dnspython, requests, cryptography, plus les binaires nmap et subfinder.

bash
pip install --break-system-packages dnspython requests cryptography
Architecture

Le projet sépare le cœur (orchestration, état, corrélation), les modules (les techniques) et la sortie (les artefacts).

core/ — le cœur
Fichier	Rôle
module_base.py	Classe abstraite ModuleBase : le contrat de tout module (name, dependencies, run(state)).
state.py	State : l'entrepôt partagé. Stocke domaines, sous-domaines, hôtes, services, certificats, technologies, et déduplique (fusion par clé).
orchestrator.py	Orchestrator : enregistre les modules, calcule l'ordre (tri topologique + détection de cycle), lance le pipeline en isolant les erreurs (un module qui échoue/timeout est loggé, le pipeline continue).
scope.py	ScopeGuard : le périmètre. Décide si une cible (IP ou nom) est in-scope ; porte aussi le rate_limit.
logger.py	Logger : journal unifié (info / error / blocked) vers stderr.
correlation.py	correlate(state) : le moteur de corrélation. Fusionne les trouvailles éparses en un record enrichi par asset, en recoupant par nom, IP et SAN.
modules/ — les techniques
Module	Type	Rôle
dns_module.py	from scratch	Résout A/AAAA/NS/SOA/MX/TXT(SPF/DMARC)/CAA/SRV via dnspython.
subdomain_module.py	hybride	wordlist + permutations (from scratch) + subfinder (passif) ; détecte et filtre le wildcard DNS.
portscan_module.py	wrapper	Scan de ports nmap (connect scan + version), parse XML, niveau de confiance.
http_fingerprint.py	from scratch	Requêtes HTTP maîtrisées (user-agent, timeout, redirections in-scope) ; serveur / framework / langage via en-têtes + corps.
tls_module.py	from scratch	Certificat X.509 (ssl + cryptography) : SAN, issuer, expiry, auto-signé, protocole/cipher.
output/ — les artefacts
Fichier	Rôle
attack_surface.py	build_map / write_map : état corrélé → attack_surface.json (machine-readable) + attack_surface.md (résumé humain, cibles prioritaires).
Racine
Fichier	Rôle
recon.py	Point d'entrée CLI : parse --domain/--module, construit scope + état, enregistre les modules, lance le pipeline, déclenche la carte.
tests/	Tests unitaires (test_state, test_orchestrator, test_scope, test_correlation, test_attack_surface, test_edge_cases).
Système de modules — ajouter un module

Tout module hérite de ModuleBase et respecte 3 points :

python
from core.module_base import ModuleBase


class MonModule(ModuleBase):
    name = "monmodule"            # nom unique (sert a --module)
    dependencies = ["dns"]        # modules a executer avant

    def run(self, state):
        # lire : state.subdomains, state.services, ...
        # respecter le scope : state.scope.check(cible)
        # ecrire : state.add_service(...), state.add_technology(...), ...
        ...

Puis on l'enregistre dans recon.py :

python
MODULES = {
    ...
    "monmodule": MonModule,
}

L'orchestrateur place le module après ses dépendances (tri topologique), lui passe l'state partagé (avec state.scope et state.logger déjà injectés), et la corrélation fusionnera ses résultats avec le reste.

Usage
./recon.py --domain <cible> [--module <nom>]
--domain (requis) : le domaine cible.
--module (optionnel) : ne lance qu'un module (+ ses dépendances) et affiche ses flags. Sans --module : run complet → génère la carte + 3 flags d'intégration (asset prioritaire, techno la plus obsolète, nombre d'assets).
Configuration
Périmètre / rate limit : ScopeGuard(domain) ; scope.rate_limit = délai entre requêtes HTTP.
Scan de ports : flags nmap dans PortscanModule._run_nmap (-sT -sV -T3 -p- --host-timeout), seuil CONF_THRESHOLD.
HTTP : USER_AGENT, TIMEOUT, MAX_REDIRECTS, WELL_KNOWN.
TLS : TIMEOUT, TLS_PORTS, INTERNAL_MARKERS.
Artefacts de sortie
attack_surface.json : inventaire complet par asset (hostnames, IPs, services+versions, SAN TLS, technologies, niveau de confiance).
attack_surface.md : résumé lisible, ouvrant sur les cibles prioritaires justifiées.
Transparence tierce (third-party transparency)

L'outil intègre deux outils externes plutôt que de les réécrire :

nmap (scan de ports)
Ce qu'il fait : nmap -sT -sV -T3 -p- ouvre une connexion TCP complète (connect scan, pas de SYN brut) sur tous les ports, puis interroge chaque port ouvert pour deviner service + version. -T3 = timing poli. Sortie XML (-oX -).
Pourquoi l'intégrer plutôt que le recoder : la base de signatures de version de nmap est le fruit de 20+ ans de contributions ; la réécrire serait inférieur et non maintenu.
Modes de défaillance connus : scan long (timeout → résultats partiels conservés) ; hôtes filtrés → faux négatifs ; -sV peut mal identifier un service exotique (d'où le niveau de confiance).
subfinder (sous-domaines passifs)
Ce qu'il fait : agrège des sources passives (certificate transparency, moteurs, bases) pour lister des sous-domaines sans interroger directement la cible.
Pourquoi l'intégrer : l'accès aux sources passives et leur parsing sont un travail à part entière, déjà résolu et maintenu.
Modes de défaillance : dépend de sources externes (peut renvoyer vide ou obsolète) ; si le binaire est absent, le module continue avec sa seule wordlist.

Les sorties de ces outils sont re-validées par The Cartographer (résolution, scope, filtre wildcard) avant d'entrer dans l'état : pas de confiance aveugle.

Limites et risques résiduels
Reconnaissance, pas exploitation : l'outil cartographie, il n'attaque pas.
Dépend de la résolution DNS : un domaine qui ne résout pas → sortie propre, aucune carte.
Énumération non exhaustive : sous-domaines basés sur wordlist + sources passives ; des hôtes sans trace publique peuvent être manqués.
Confiance variable : confirmed / probable reflètent la corroboration ; un service vu par un seul module reste incertain.
Risques résiduels tiers : nmap (-sV) et subfinder peuvent produire des faux positifs/négatifs hors du contrôle de l'outil ; leurs sorties sont des indices, pas des vérités.
Scope strict : tout ce qui est hors périmètre est bloqué et loggé ; par conception l'outil ne sort jamais du scope.
