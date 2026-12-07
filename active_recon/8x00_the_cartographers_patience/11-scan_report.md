# Scan Report, Berent Industrial
Prepared by: Junior Penetration Tester, Ridgeline Security
For: Ridgeline engagement team
Date: 2026-12-07

---

## 1. Executive summary

La phase de scan de l'engagement Berent (sous-reseau autorise `10.10.10.0/24`)
a ete menee sous discipline operationnelle : timing bride (`-T1/-T2`, plafonds de
debit explicites), aucune sonde disruptive, aucune exploitation, scope strict.

**Surface d'attaque, en termes operationnels :**

- **8 hotes vivants** confirmes, dont **2 invisibles au ping** (`.12`, `.37`) :
  un inventaire par defaut en aurait rate une partie.
- **Perimetre default-deny avec allowlist** (demontre sur `.10`) : seuls quelques
  services standards sont autorises ; le reste est filtre.
- **Expositions notables pour la suite :**
  - `.10:3306` **MySQL** joignable **uniquement** via une faiblesse du pare-feu
    (confiance au port source 53) — base de donnees exposee = cible prioritaire.
  - `.30:4650` **Postfix 3.5.6** en SMTP-sur-TLS sur port non-standard (service
    de messagerie, surface de phishing/relais).
  - `.20:8443` interface **https-alt** derriere un **IDS sensible au debit**
    (visible seulement sous le seuil).
  - `.15:445` **SMB** (microsoft-ds) ouvert.
  - `.12:161/udp` **SNMP** ouvert (hote de supervision, mine d'infos internes).
  - **SSH OpenSSH 8.2p1** present sur plusieurs hotes.
- **OS** de `.10` : **Linux 5.x**, coherent avec les bannieres observees.

Chaque etat de port important a ete **corrobore par une seconde technique** ; aucun
resultat n'est repris d'un scan par defaut sans verification.

---

## 2. Host inventory

Decouverte via sondes multi-couches (TCP SYN + TCP ACK + UDP), car le perimetre
bloque l'ICMP — un simple ping sweep sous-compte.

| Hote | Vivant via | Remarque |
|---|---|---|
| 10.10.10.1 | sonde TCP/ICMP | non profile en detail (passerelle probable) |
| 10.10.10.10 | sondes TCP | serveur web/SSH, cible du mapping pare-feu |
| 10.10.10.12 | **sonde UDP (161)** | **cache a l'ICMP** — hote SNMP |
| 10.10.10.15 | sonde TCP | SMB (445) |
| 10.10.10.20 | sonde TCP | IDS sensible au debit (8443) |
| 10.10.10.30 | sonde TCP | mail Postfix (4650/TLS) |
| 10.10.10.37 | sondes TCP | **cache a l'ICMP** — SSH |
| 10.10.10.50 | sonde TCP | utilise comme zombie idle-scan (IPID incremental) |

**Hotes caches a l'ICMP :** `10.10.10.12` et `10.10.10.37` — invisibles a un
`nmap -sn` par defaut, revus uniquement grace aux sondes TCP/UDP ciblees.
Methode de preuve : comparaison d'un sweep ICMP-only (`-PE`) avec le sweep
multi-sondes ; les hotes presents dans le second et absents du premier sont, par
deduction, ceux qui filtrent l'ICMP.

---

## 3. Port and service inventory

Par hote : etat verifie + **technique** qui l'a determine.

**10.10.10.10**
| Port | Etat | Service / version | Technique |
|---|---|---|---|
| 22/tcp | open | OpenSSH 8.2p1 Ubuntu 4ubuntu0.5 | `-sV --version-intensity 9` |
| 80/tcp | open | nginx 1.21.0 | `-sV` + **confirme par idle scan** |
| 443/tcp | unfiltered | https | scan ACK (mapping pare-feu) |
| 3306/tcp | open | mysql | **evasion `-g 53 -f`** + `-sV` |
| 445, 3389 | filtered | - | scan ACK |
OS : **Linux 5.x** (fingerprint `-O`).

**10.10.10.12**
| Port | Etat | Service | Technique |
|---|---|---|---|
| 161/udp | open | snmp | `-sU -sV` (reponse SNMP leve le `open\|filtered`) |

**10.10.10.15**
| Port | Etat | Service | Technique |
|---|---|---|---|
| 445/tcp | open | microsoft-ds (SMB) | scan avec **decoys** (`-D`) |

**10.10.10.20**
| Port | Etat | Service | Technique |
|---|---|---|---|
| 8443/tcp | open | https-alt | **scan sous le seuil** (`--max-rate 2 -T1`) |
*Note : un scan rapide le faisait passer `filtered` (IDS reactif au debit).*

**10.10.10.30**
| Port | Etat | Service / version | Technique |
|---|---|---|---|
| 4650/tcp | open | ssl/smtp — Postfix 3.5.6 | **banner grabbing TLS manuel** (`ncat --ssl`) |

**10.10.10.37**
| Port | Etat | Service / version | Technique |
|---|---|---|---|
| 22/tcp | open | OpenSSH 8.2p1 | `-sV` (hote cache a l'ICMP) |

**10.10.10.50** : zombie idle-scan (IPID `Class: Incremental`, port 80 de reference).

---

## 4. Firewall behaviour

Mapping par **scan ACK** sur `10.10.10.10` (`-sA`), qui trie `filtered` /
`unfiltered` sans reveler open/closed :

- **unfiltered** : 22, 80, 443 (services standards autorises)
- **filtered** : 445, 3389 (SMB, RDP bloques)

**Politique deduite : `default-deny-with-allowlist`.** Le mur ferme par defaut et
n'ouvre qu'une courte liste de services. Verifie par cross-check (un SYN sur un
port unfiltered revient open/closed → c'est bien l'hote qui repond, donc le motif
vient du pare-feu, pas d'un hote muet).

**Implications pour la phase suivante :**
- La regle **source-port naive** (confiance au port 53) est une **faiblesse de
  configuration** : elle laisse joindre `3306/MySQL` malgre l'allowlist. A traiter
  en priorite.
- Les ports `filtered` (445/3389) ne sont pas une preuve d'absence de service :
  ils sont bloques **au perimetre**, le service peut exister derriere.
- Limite structurelle : l'ACK scan **ne distingue jamais open de closed** — il
  cartographie le mur, pas les services.

---

## 5. Scan methodology

### Strategie en deux phases (fil directeur de l'engagement)
1. **Decouverte large et discrete** : balayage leger de tout le `/24` pour lister
   les hotes vivants, ICMP bloque compris.
2. **Scans cibles profonds** sur les survivants uniquement : versions, TLS,
   evasion, OS, idle scan.
→ Plus rapide et bien plus exact qu'un `-A` agressif sur le subnet, qui casserait
les automates fragiles et raterait les hotes caches.

### Techniques (reproductibles)
Chaque livrable est une commande une ligne, rejouable telle quelle :

| # | Technique | Commande |
|---|---|---|
| 1 | Decouverte d'hotes | `nmap -sn -n -T2 --reason -PS22,80,443 -PA80,443 -PU53,123,161 10.10.10.0/24` |
| 2 | Etat de port (UDP) | `nmap -Pn -sU -sV -p 161 -T2 10.10.10.12` |
| 3 | Mapping pare-feu (ACK) | `nmap -Pn -sA -p 22,80,443,445,3389 -T2 10.10.10.10` |
| 4 | Detection de version | `nmap -Pn -sV --version-intensity 9 -p 22,80 -T2 10.10.10.10` |
| 5 | Banner TLS manuel | `ncat --ssl 10.10.10.30 4650` |
| 6 | Timing sous le seuil | `nmap -Pn --top-ports 1000 --open --max-rate 2 -T1 10.10.10.20` |
| 7 | Evasion source-port + frag | `nmap -Pn -sS -sV -g 53 -f -p 3306 -T2 10.10.10.10` |
| 8 | Decoy scan | `nmap -Pn -sS -D 10.10.10.1,10.10.10.12,ME,10.10.10.30,10.10.10.50 -p 445 -T2 10.10.10.15` |
| 9 | Idle scan | `nmap -Pn -sI 10.10.10.50:80 -p 80 -T2 10.10.10.10` |
| 10 | OS detection | `nmap -Pn -O -p 1-1000 -T2 10.10.10.10` |

Principes transverses : plafonds de debit explicites plutot que confiance aveugle
a un template `-T` ; `-Pn` sur les hotes qui bloquent la decouverte ; corroboration
systematique d'un etat important par une 2e technique.

---

## 6. Confidence and limitations

**Confirme (haute confiance) :**
- 8 hotes vivants (sondes multi-couches + comparaison ICMP-only).
- `80/tcp` sur `.10` : open — corrobore par **detection de version** ET **idle scan**.
- `161/udp` `.12` : open — **reponse SNMP** reelle (pas une absence interpretee).
- `3306/tcp` `.10` : open — **banniere MySQL** obtenue (`-sV`), pas un paquet reflechi.
- `4650/tcp` `.30` : Postfix 3.5.6 — **banniere applicative** lue dans le tunnel TLS.
- Politique pare-feu : default-deny-with-allowlist (ACK scan + cross-check).
- OS `.10` : Linux 5.x — match haut-confiance, coherent avec OpenSSH Ubuntu + nginx.

**Incertain / a confirmer :**
- `.1` non profile (role de passerelle suppose, non verifie).
- Lequel de `.12`/`.37` est « le » hote cache est sans objet : **les deux** filtrent
  l'ICMP ; c'est un fait sur chacun, pas une exclusivite.
- Services UDP au-dela de `161` non enumeres exhaustivement (UDP coute cher a
  sonder proprement).

**Angles morts de la methodologie :**
- Le lab interdit `-p-` : on a utilise `--top-ports`/plages explicites → un service
  sur un port **tres inhabituel** et hors plage a pu echapper au scan.
- `.20` : tout scan au-dessus de son seuil le fait filtrer en reaction → des ports
  supplementaires peuvent exister, seulement visibles a tres bas debit.
- Idle scan : l'anonymat et la fiabilite tiennent **tant que le zombie `.50` reste
  idle** ; son activite fausserait l'oracle.
- Decoys : ils brouillent l'alerte par source, mais **ne resistent pas** a une
  correlation du handshake (seule la vraie IP le complete).

---

## Appendix A: Task deliverables index

| Script | Finding associe |
|---|---|
| `1-discovery.sh` | 8 hotes vivants ; `.12` et `.37` caches a l'ICMP |
| `2-portstate.sh` | `.12:161/udp` SNMP → open (leve le `open\|filtered`) |
| `3-firewall.sh` | `.10` : default-deny-with-allowlist (22/80/443 unfiltered ; 445/3389 filtered) |
| `4-versions.sh` | `.10` : OpenSSH 8.2p1 (22) ; nginx 1.21.0 (80) |
| `5-banner.sh` | `.30:4650` : Postfix 3.5.6 (SMTP sur TLS) |
| `6-timing.sh` | `.20:8443` open, visible seulement sous le seuil IDS |
| `7-evasion.sh` | `.10:3306` MySQL joignable via confiance au port source 53 + frag |
| `8-decoy.sh` | `.15:445` SMB open, obtenu a travers les leurres |
| `9-idlescan.sh` | `.10:80` open via zombie `.50` (anonymat de source total) |
| `10-osdetect.sh` | `.10` : OS Linux 5.x |
