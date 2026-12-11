# 8x03 – The Script Nobody Wrote

## Présentation du projet

Ce projet consiste à développer une suite de scripts personnalisés pour le **Nmap Scripting Engine (NSE)** en utilisant le langage Lua.

L'objectif est de dépasser les capacités des scripts intégrés à Nmap afin de découvrir, identifier et analyser des services spécifiques qui ne sont pas reconnus par les scripts standards.

Le projet est réalisé dans le cadre d'un audit de sécurité autorisé pour **Talvi Systems**, un fournisseur de services cloud basé à Tallinn.

L'ensemble des opérations est effectué dans le respect des règles d'engagement (Rules of Engagement).

## Contexte

- **Entreprise :** Ridgeline Security
- **Responsable technique :** Karim Haddad
- **Client :** Talvi Systems
- **Environnement :** Ubuntu 22.04
- **Outil principal :** Nmap / NSE
- **Langage :** Lua
- **Objectif :** Reconnaissance, identification de services, détection de vulnérabilités et audit de crédentiels.

### Services ciblés

| Service | Adresse | Description |
|---|---|---|
| Console Web | talvi.example:8080 | Service HTTP |
| Passerelle HTTPS | talvi.example:8443 | Service HTTPS |
| Gestion personnalisée | talvi.example:9700 | Protocole propriétaire |

## Objectifs pédagogiques

- Comprendre et modifier des scripts NSE existants.
- Développer des scripts de découverte personnalisés.
- Identifier des services utilisant des protocoles propriétaires.
- Détecter des vulnérabilités avec la bibliothèque `vulns`.
- Utiliser correctement les états de vulnérabilité.
- Développer un script d'audit de crédentiels avec la bibliothèque `brute`.
- Centraliser les résultats avec le registre Nmap.
- Produire des résultats structurés et exploitables.

## Architecture du projet

Le projet comprend huit scripts NSE répartis en cinq couches :

1. **Modification d'un script existant :** comprendre et modifier un script NSE.
2. **Découverte :** détecter les services et leurs caractéristiques.
3. **Identification et fingerprinting :** communiquer avec le protocole propriétaire de Talvi Systems.
4. **Détection de vulnérabilités :** vérifier les vulnérabilités potentielles avec la bibliothèque `vulns`.
5. **Audit et consolidation :** vérifier les crédentiels autorisés et centraliser les résultats dans le registre Nmap.

## Structure des fichiers

```text
8x03_the_script_nobody_wrote/
│
├── README.md
│
├── 1-modify_detect.nse
├── 2-service_discovery.nse
├── 3-version_detection.nse
├── 4-custom_fingerprint.nse
├── 5-vulnerability_detection.nse
├── 6-credential_audit.nse
├── 7-lockout_aware_audit.nse
├── 8-registry_report.nse
│
├── reference/
│   ├── NSE_README.md
│   ├── BUILTIN_EXAMPLES.md
│   └── TALVI_PROTOCOL_NOTES.md
│
└── wordlists/
    ├── task6-users.txt
    ├── task6-passwords.txt
    ├── task7-users.txt
    └── task7-passwords.txt
```

*Remarque : les noms des scripts sont indicatifs et doivent être adaptés aux noms exacts demandés dans les tâches du projet.*

## Règles de sécurité

Ce projet est exclusivement destiné à un environnement de laboratoire autorisé.

Les règles suivantes doivent être respectées :

- Ne jamais se connecter directement aux machines cibles par SSH.
- Effectuer les opérations depuis le poste de travail Ubuntu fourni.
- Ne pas réaliser d'exploitation de vulnérabilités.
- Ne pas modifier les données ou la configuration des services.
- Respecter les seuils de verrouillage des comptes.
- Ne jamais provoquer volontairement un déni de service.
- Limiter les tests aux opérations autorisées par les règles d'engagement.

## Gestion des états de vulnérabilité

Une attention particulière est portée à la précision des résultats.

| État | Signification | Condition |
|---|---|---|
| `LIKELY_VULN` | Vulnérabilité probable | Correspondance basée uniquement sur la version |
| `VULN` | Vulnérabilité confirmée | Comportement vulnérable observé |
| `EXPLOIT` | Exploitation réalisée | État interdit dans ce projet |

Une version logicielle vulnérable ne constitue pas une preuve suffisante.

Un correctif rétroporté peut corriger une vulnérabilité sans modifier le numéro de version affiché.

Par conséquent :

- Une correspondance de version seule doit produire `LIKELY_VULN`.
- Une confirmation comportementale permet de produire `VULN`.
- L'état `EXPLOIT` ne doit jamais être utilisé.

## Exécution des scripts

Les scripts sont exécutés avec le véritable moteur NSE de Nmap.

Exemple :

```bash
nmap -sT -Pn \
  --script ./1-modify_detect.nse \
  -p 8080 talvi.example
```

Pour identifier le service personnalisé :

```bash
nmap -sT -Pn \
  --script ./4-custom_fingerprint.nse \
  -p 9700 talvi.example
```

Pour exécuter un script sur plusieurs ports :

```bash
nmap -sT -Pn \
  --script ./5-vulnerability_detection.nse \
  -p 8080,8443,9700 talvi.example
```

Les commandes doivent être adaptées aux règles d'exécution de chaque script.

## Bibliothèques NSE utilisées

| Bibliothèque | Fonction |
|---|---|
| `shortport` | Définition des règles de sélection des ports |
| `stdnse` | Production de sorties structurées |
| `http` | Communication HTTP |
| `comm` | Communication réseau |
| `vulns` | Détection et classification des vulnérabilités |
| `brute` | Audit de crédentiels |
| `creds` | Gestion des crédentiels |
| `unpwdb` | Chargement des listes d'utilisateurs et de mots de passe |

## Vérifications et tests

Chaque script doit être testé individuellement avec Nmap.

Les vérifications comprennent :

- La validité de la syntaxe Lua.
- La conformité à l'architecture NSE.
- Le bon fonctionnement de la règle d'exécution.
- La gestion des erreurs réseau.
- La production de résultats structurés.
- Le respect des états de vulnérabilité.
- La prévention du verrouillage des comptes.
- L'absence d'erreurs Lua non interceptées.

## Résultat attendu

À la fin du projet, nous devons disposer d'une suite de huit scripts NSE personnalisés permettant :

- D'identifier les services présents.
- De reconnaître le protocole propriétaire de Talvi Systems.
- De détecter les vulnérabilités potentielles et confirmées.
- D'effectuer un audit de crédentiels contrôlé.
- De centraliser les résultats dans le registre Nmap.

## Conclusion

Ce projet permet de développer des compétences avancées en reconnaissance réseau et en développement de scripts NSE.

L'objectif n'est pas simplement d'utiliser les scripts existants de Nmap, mais de savoir concevoir des outils adaptés à des services spécifiques.

La priorité reste la fiabilité des résultats, la confirmation des vulnérabilités et le respect strict des règles d'engagement.

**Ridgeline Security – Projet 8x03**
