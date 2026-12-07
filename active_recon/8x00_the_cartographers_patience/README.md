# 8x00 - The Cartographer's Patience

## Présentation

Ce projet consiste à réaliser une phase de reconnaissance réseau et de scan de ports avec **Nmap**, dans le cadre d'un test d'intrusion autorisé sur l'infrastructure de Berent Industrial.

L'objectif est d'identifier les machines actives, les ports ouverts ou filtrés, les services disponibles, leurs versions et les systèmes d'exploitation, tout en respectant les règles de sécurité et en limitant la détection.

## Environnement

- **OS :** Ubuntu 22.04
- **Outils :** Nmap, OpenSSL, Netcat, Curl, jq
- **Langage :** Bash
- **Réseau autorisé :** `10.10.10.0/24`
- **Répertoire du projet :** `/home/student/active_recon/8x00_the_cartographers_patience`

## Objectifs

- Découvrir les machines actives du réseau.
- Identifier les ports ouverts, fermés et filtrés.
- Analyser les règles du pare-feu.
- Détecter les services et leurs versions.
- Récupérer manuellement les bannières des services.
- Adapter les scans pour limiter la détection.
- Utiliser différentes techniques Nmap.
- Identifier les systèmes d'exploitation.
- Produire un rapport de scan précis et reproductible.

## Structure du projet

Le projet comprend :

- `1-discovery.sh` : découverte des machines.
- `2-*.sh` à `10-*.sh` : différentes techniques de scan réseau.
- `README.md` : documentation du projet.
- Un rapport final regroupant les résultats et les observations.

## Utilisation

Se connecter à la machine de laboratoire :

```bash
ssh student@[PROVIDED_IP]
```

Accéder au répertoire du projet :

```bash
cd /home/student/active_recon/8x00_the_cartographers_patience
```

Rendre un script exécutable :

```bash
chmod +x 1-discovery.sh
```

Lancer un test avec le laboratoire :

```bash
scanlab ./1-discovery.sh
```

## Règles de sécurité

- Scanner uniquement le réseau autorisé `10.10.10.0/24`.
- Ne pas utiliser de scans agressifs (`-T5`).
- Ne pas lancer de scans globaux avec `-A`.
- Éviter les techniques susceptibles de perturber les services.
- Ne réaliser aucune tentative d'exploitation.
- Vérifier les résultats ambigus avec une seconde technique.
- Conserver les sorties originales de Nmap.

## Résultat attendu

À la fin du projet, fournir des scripts Bash fonctionnels et reproductibles ainsi qu'un rapport présentant :

- Les machines découvertes.
- Les ports et leurs états.
- Les services et versions identifiés.
- Les systèmes d'exploitation détectés.
- Les méthodes de scan utilisées.
- Les limites et incertitudes de l'analyse.

## Auteur

Projet réalisé dans le cadre d'un exercice de cybersécurité et de test d'intrusion autorisé.
