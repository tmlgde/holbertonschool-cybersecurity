# Rapport de reconnaissance — cartograph.example

**Cible :** cartograph.example
**Phase :** Reconnaissance (pre-engagement)
**Outil :** The Cartographer v1.0
**Classification :** Interne — Red Team
**Date :** 2026-12-04

---

## 1. Resume executif

La reconnaissance de `cartograph.example` a correle **5 assets in-scope** a partir
des trouvailles DNS, sous-domaines, scan de ports, TLS et fingerprinting HTTP.
Tous les assets sont classes **confirmed** (corrobores par plusieurs modules).

Points d'attention majeurs :

- **Interface d'administration exposee sur port non-standard** :
  `admin.cartograph.example:54321` sert une interface web (nginx) — cible
  prioritaire pour l'analyse de vulnerabilites.
- **Fuite de noms internes via TLS** : un certificat **mutualise** couvre les SAN
  `api`, `www`, `portal`, `cartograph`, **`internal-mgmt.cartograph.example`**
  (nom d'infrastructure interne) et **`assets.partner-cdn.test`** (domaine
  partenaire hors perimetre primaire).
- **Versions logicielles obsoletes et homogenes** : **nginx 1.18.0** sur tout le
  parc, **Django 3.2.18** sur le portail/api, **OpenSSH 8.9p1** generalise.
- **Services recurrents 3000/3001** ouverts sur l'ensemble des hotes (identite
  de service incertaine — voir limites).

## 2. Inventaire de surface d'attaque par couche

### 2.1 Couche DNS
- Nameserver primaire (SOA) : `ns1.cartograph.example`
- SPF : `include:_spf.cartograph.example`
- SRV : `_sip._tcp` (5060), `_autodiscover._tcp` (443 -> portal)
- **Wildcard DNS detecte** : `127.40.0.70` — les sous-domaines inexistants
  resolvent vers cette IP ; ils ont ete **filtres** pour ne pas polluer la carte.

### 2.2 Couche hotes / sous-domaines
7 sous-domaines valides (wildcard exclu) : `www`, `portal`, `api`, `admin`,
`internal-svc`, `mail`, `ns1`.

| Asset (cluster) | IP(s) | Remarque |
|---|---|---|
| api / www / portal / cartograph | 127.40.0.10, .20, .30 | regroupes par certificat TLS mutualise |
| admin.cartograph.example | 127.40.0.40 | interface d'admin |
| internal-svc.cartograph.example | 127.40.0.50 | nom interne expose publiquement |
| mail.cartograph.example | 127.40.0.60 | |
| ns1.cartograph.example | 127.40.0.53 | nameserver |

### 2.3 Couche services (ports ouverts)

| Asset | Ports / services |
|---|---|
| api/www/portal | 22 (OpenSSH 8.9p1), 80 & 443 (nginx 1.18.0), 3000, 3001 |
| admin | 22 (OpenSSH 8.9p1), 3000, 3001, **54321 (nginx 1.18.0 — admin web)** |
| internal-svc | 22, 3000, 3001, 80 (nginx 1.18.0) |
| mail | 22, 3000, 3001, 80 (nginx 1.18.0) |
| ns1 | 22, 3000, 3001 |

### 2.4 Couche TLS
Certificat **mutualise** presente sur le cluster api/www/portal, avec les SAN :
`api.cartograph.example`, `www.cartograph.example`, `portal.cartograph.example`,
`cartograph.example`, `internal-mgmt.cartograph.example`,
`assets.partner-cdn.test`. Aucun certificat auto-signe detecte sur le parc scanne.

### 2.5 Couche technologies (HTTP)
- Serveur : **nginx/1.18.0** (uniforme)
- Framework : **Django/3.2.18** (portail / api)
- Les en-tetes et le corps confirment ces technos (fingerprinting from scratch).

## 3. Cibles priorisees pour l'analyse de vulnerabilites

1. **Cluster api / www / portal** (`127.40.0.10-30`) — surface la plus large :
   5 services ouverts, Django 3.2.18 (framework applicatif, surface
   d'exploitation la plus riche), certificat divulguant noms internes et
   partenaire. **Priorite maximale.**
2. **admin.cartograph.example:54321** — interface d'administration web sur port
   non-standard : cible classique d'acces initial (auth faible, panels exposes).
3. **internal-svc.cartograph.example** — ressource au nommage **interne** exposee
   publiquement : souvent moins durcie car supposee privee.
4. **mail.cartograph.example** — service de messagerie : vecteur de phishing /
   relais, surface SMTP a explorer.
5. **ns1.cartograph.example** — nameserver : SSH + services 3000/3001 ;
   compromission = controle de la resolution DNS.

## 4. Methodologie (par module)

- **dns_module** (from scratch, dnspython) : resolution A/AAAA/NS/SOA/MX/TXT
  (SPF, DMARC)/CAA/SRV ; fournit IP racines + enregistrements.
- **subdomain_module** (hybride) : wordlist + permutations + `subfinder` (passif) ;
  **detection et filtrage du wildcard** (127.40.0.70) pour eviter les faux positifs.
- **portscan_module** (wrapper nmap) : `-sT -sV -T3 -p-` ; parse XML ; niveau de
  confiance par service (seuil nmap `conf >= 7`).
- **tls_module** (from scratch, ssl + cryptography) : extraction SAN / issuer /
  expiry / auto-signe ; verification desactivee **volontairement** pour inspecter
  meme les certificats non fiables.
- **http_fingerprint** (from scratch, requests) : requetes maitrisees (user-agent
  identifiable, timeout, redirections in-scope) ; deduction serveur / framework /
  langage via en-tetes puis corps.
- **correlation** : recoupement des trouvailles par **nom, IP et SAN** en un
  record enrichi par asset.
- **output** : generation de `attack_surface.json` (machine) + ce rapport.

## 5. Limites et incertitude (niveaux de confiance)

- Tous les assets sont **confirmed** (vus par au moins deux modules).
- **Sur-agregation par certificat** : le cluster api/www/portal regroupe 3 IP et
  6 noms car ils partagent un certificat mutualise. C'est conforme au recoupement
  par SAN, mais a garder a l'esprit : ce sont possiblement des hotes distincts
  derriere un meme certificat.
- **Identite de service incertaine sur 3000/3001** : nmap les etiquette par
  defaut (`ppp`, `nessus`) sur la base du numero de port ; l'**ouverture** du port
  est confirmee, mais le **service reel** reste a verifier en phase suivante.
- **Perimetre** : `assets.partner-cdn.test` apparait dans un SAN mais releve d'un
  tiers (partenaire CDN) — a traiter hors engagement sauf autorisation explicite.
- **Reconnaissance uniquement** : aucune exploitation n'a ete tentee.

## 6. Appendice — index finding -> module producteur

| Finding | Module source |
|---|---|
| IP racines (127.40.0.x), NS, SOA, SPF, SRV | dns_module |
| Wildcard DNS 127.40.0.70 | subdomain_module |
| Sous-domaines (www, portal, api, admin, internal-svc, mail, ns1) | subdomain_module (+ subfinder) |
| Ports ouverts & versions (22/80/443/3000/3001/54321) | portscan_module (nmap) |
| SAN du certificat mutualise (dont internal-mgmt, assets.partner-cdn.test) | tls_module |
| Technologies nginx 1.18.0 / Django 3.2.18 | http_fingerprint |
| Regroupement en 5 assets correles | correlation |
| Priorisation & justification | output/attack_surface |
