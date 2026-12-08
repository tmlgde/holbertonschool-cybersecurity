# 8x01 - Behind the Open Door

## Présentation

Ce projet consiste à réaliser une phase d'énumération de services réseau dans le cadre d'un test d'intrusion autorisé sur l'infrastructure de Carmichael & West LLP.

L'objectif est d'identifier les informations accessibles à travers trois protocoles :

- **SMB** : découverte des partages, utilisateurs, domaine et permissions.
- **SNMP** : récupération des informations système, processus et ports internes.
- **LDAP** : énumération de l'annuaire, des utilisateurs et des attributs.

Les informations collectées doivent ensuite être croisées afin d'identifier des liens entre les différents services.

## Environnement

- **OS :** Ubuntu 22.04
- **Langages :** Bash et Python 3
- **Outils :** smbclient, rpcclient, smbmap, snmpwalk, snmpget, ldapsearch, jq
- **Client :** Carmichael & West LLP
- **Répertoire du projet :** `/home/student/active_recon/8x01_behind_the_open_door`

## Cibles autorisées

| Hôte | Service | Port |
|---|---|---|
| `files.carmichael.lab` | SMB | 445/TCP |
| `monitor.carmichael.lab` | SNMP | 161/UDP |
| `directory.carmichael.lab` | LDAP | 389/TCP |
| `carmichael.lab` | Application Web | 8080/TCP |

## Objectifs

- Énumérer les partages SMB et leurs permissions.
- Identifier les utilisateurs grâce au RID cycling.
- Explorer les informations accessibles via SNMP.
- Identifier une communauté SNMP valide.
- Parcourir l'ensemble de la MIB.
- Interroger et extraire les informations LDAP.
- Identifier les informations sensibles exposées.
- Croiser les résultats SMB, SNMP et LDAP.
- Démontrer les liens entre les informations découvertes.
- Produire un rapport précis et reproductible.

## Structure du projet

Le projet comprend plusieurs scripts et programmes dédiés aux techniques d'énumération :

- Scripts Bash pour SMB.
- Scripts Bash pour SNMP.
- Scripts Bash et Python pour LDAP.
- Programme Python pour la corrélation des résultats.
- `README.md` : documentation du projet.
- Un rapport final regroupant les découvertes.

Chaque livrable doit porter un nom correspondant à la technique utilisée, et non au numéro de la tâche.

## Installation et accès

Se connecter à la machine de laboratoire :

```bash
ssh student@[PROVIDED_IP]
```

Accéder au répertoire du projet :

```bash
cd /home/student/active_recon/8x01_behind_the_open_door
```

Rendre un script exécutable :

```bash
chmod +x nom_du_script.sh
```

Lancer un script :

```bash
./nom_du_script.sh
```

Pour un programme Python :

```bash
python3 nom_du_script.py
```

Vérifier le style du code Python :

```bash
pycodestyle nom_du_script.py
```

## Outils disponibles

- `smbclient` : exploration des partages SMB.
- `rpcclient` : interrogation des informations RPC.
- `smbmap` : analyse des permissions SMB.
- `onesixtyone` : recherche de communautés SNMP.
- `snmpwalk` : exploration complète de la MIB.
- `snmpget` : récupération de valeurs SNMP.
- `ldapsearch` : interrogation de l'annuaire LDAP.
- `ldapwhoami` : vérification de l'identité LDAP.
- `python3` : automatisation et corrélation des résultats.

## Règles de sécurité

- Énumérer uniquement les quatre hôtes autorisés.
- Ne pas accéder directement aux machines cibles.
- Ne pas rechercher de shell ou d'accès root.
- Ne réaliser aucune exploitation.
- Ne pas effectuer de modification sur les services.
- Ne pas effectuer de déni de service ni de cassage de mots de passe.
- Utiliser uniquement les identifiants légitimement découverts et sur le service auquel ils appartiennent.
- Conserver les résultats reproductibles.
- Identifier les informations consultées et celles qui n'ont pas pu être ouvertes.

## Résultat attendu

À la fin du projet, fournir des scripts et programmes fonctionnels permettant de :

- Énumérer les informations SMB.
- Explorer les données SNMP.
- Extraire les informations LDAP.
- Identifier les données sensibles exposées.
- Corréler les résultats des trois protocoles.
- Mettre en évidence les relations entre les informations découvertes.

Un rapport final devra présenter les résultats, les méthodes utilisées, les preuves collectées et les limites de l'énumération.

## Auteur

Projet réalisé dans le cadre d'un exercice de cybersécurité et de test d'intrusion autorisé.
