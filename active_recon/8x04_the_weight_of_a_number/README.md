# 8x04 – The Weight of a Number

## Description

Ce projet consiste à développer une chaîne d'analyse de vulnérabilités permettant de transformer les résultats bruts de plusieurs scanners en une évaluation des risques contextualisée et exploitable.

À partir des rapports générés par Nikto, OpenVAS et Nessus, l'objectif est de normaliser, corréler, vérifier et prioriser les vulnérabilités en fonction de leur impact réel sur l'environnement du client.

Le projet est réalisé dans le cadre d'une mission de sécurité menée par Ridgeline Security pour **Aurum Pay**, un prestataire de paiement basé à São Paulo.

Le principe fondamental du projet est le suivant :

> Le CVSS mesure la gravité d'une vulnérabilité, pas le risque réel qu'elle représente dans un environnement donné.

## Objectifs pédagogiques

À travers ce projet, l'objectif est d'apprendre à :

- Normaliser les résultats de plusieurs scanners dans un schéma JSON commun.
- Analyser les rapports XML de Nikto, OpenVAS et Nessus.
- Corréler les vulnérabilités à partir de caractéristiques techniques communes plutôt que de simples intitulés.
- Identifier les faux positifs et évaluer le niveau de confiance des résultats.
- Vérifier les vulnérabilités contestées à l'aide de requêtes HTTP sécurisées.
- Comprendre et exploiter les vecteurs CVSS v3.1 et v4.0.
- Recalculer les scores environnementaux en fonction de la criticité des actifs.
- Intégrer les données de renseignement sur les menaces KEV et EPSS.
- Prioriser les vulnérabilités selon leur risque réel pour l'entreprise.
- Générer automatiquement des rapports structurés aux formats JSON et CSV avec Python.

## Environnement technique

| Élément | Description |
|---|---|
| Client | Aurum Pay |
| Entreprise | Ridgeline Security |
| Responsable technique | Karim Haddad |
| Système d'exploitation | Ubuntu 22.04 |
| Langage | Python 3.8+ |
| Sources d'analyse | Nikto, OpenVAS, Nessus |
| Vérification | Requêtes HTTP sécurisées |
| Formats de sortie | JSON, CSV |

## Structure du projet

```text
8x04_the_weight_of_a_number/
│
├── README.md
├── README_FIRST.md
├── engagement_brief.md
├── rules_of_engagement.md
│
├── reports/
│   ├── nikto.xml
│   ├── openvas.xml
│   └── scan.nessus
│
├── context/
│   ├── asset_model.json
│   ├── threat_context.json
│   ├── kev.json
│   └── epss.csv
│
├── reference/
│   ├── unified_schema.json
│   ├── cvss_helper.py
│   ├── SCHEMA_GUIDE.md
│   ├── SCANNER_FORMAT_NOTES.md
│   ├── CVSS_VERSION_NOTES.md
│   ├── OUTPUT_CONTRACTS.md
│   └── output_examples.md
│
├── outputs/
│
├── 1-normalize.py
├── 2-correlate.py
├── 3-coverage.py
├── 4-triage.py
├── 5-verify.py
├── 6-verify-results.py
├── 7-classify.py
├── 8-rescore.py
└── 9-prioritize.py
```

## Déroulement du projet

Le pipeline d'analyse est organisé en neuf étapes successives.

1. **Normalisation :** analyser les trois rapports de scan et convertir les vulnérabilités dans un schéma commun avec un niveau de confiance.
2. **Corrélation :** identifier les vulnérabilités communes aux différents scanners à partir de leurs identifiants et caractéristiques techniques.
3. **Analyse de couverture :** mesurer les accords, les divergences et les éventuelles lacunes entre les scanners.
4. **Triage :** examiner les résultats et identifier les faux positifs potentiels à partir de signaux techniques documentés.
5. **Vérification :** effectuer des contrôles HTTP non intrusifs sur l'environnement de test autorisé.
6. **Résultats de vérification :** enregistrer les vulnérabilités confirmées, réfutées ou impossibles à déterminer.
7. **Classification :** établir le niveau de confiance des vulnérabilités et déterminer celles qui disposent de preuves suffisantes.
8. **Recalcul environnemental :** recalculer les scores CVSS v3.1 et v4.0 en tenant compte des métriques environnementales et de la criticité des actifs.
9. **Priorisation :** combiner la gravité environnementale, les données KEV, la probabilité EPSS et l'impact métier afin de produire un ordre de correction pertinent.

Chaque script exploite les résultats de l'étape précédente et génère des données structurées pour la suivante.

## Principes de sécurité

### Gravité et risque : deux notions différentes

Les scores CVSS de base mesurent la gravité technique d'une vulnérabilité indépendamment de l'organisation concernée.

Le risque réel dépend notamment de :

- La criticité de l'actif concerné.
- L'impact sur les activités de l'entreprise.
- Les exigences de sécurité.
- L'exposition de la vulnérabilité.
- L'exploitation connue dans le monde réel.
- La probabilité d'exploitation.

### Corrélation des scanners

Aucun scanner n'est considéré comme une source de vérité absolue.

L'accord entre plusieurs scanners indépendants augmente le niveau de confiance. Les divergences doivent être analysées et faire l'objet d'investigations complémentaires.

### Vérification sécurisée

Les vérifications sont limitées aux méthodes autorisées et non intrusives :

- Requêtes HTTP GET.
- Requêtes HTTP HEAD.
- Requêtes HTTP OPTIONS.
- Inspection des en-têtes HTTP et des bannières.
- Vérification de l'existence de ressources.

L'exploitation de vulnérabilités, les injections, le contournement d'authentification, les attaques sur les identifiants, les modifications de données et les attaques par déni de service sont strictement interdits.

### Renseignement sur les menaces

Deux sources de renseignement sont intégrées :

- **CISA KEV :** catalogue des vulnérabilités connues pour être exploitées dans la nature.
- **EPSS :** estimation de la probabilité qu'une vulnérabilité soit exploitée.

## Exécution

Les scripts doivent être exécutés dans l'ordre depuis le répertoire du projet :

```bash
python3 1-normalize.py
python3 2-correlate.py
python3 3-coverage.py
python3 4-triage.py
python3 5-verify.py
python3 6-verify-results.py
python3 7-classify.py
python3 8-rescore.py
python3 9-prioritize.py
```

Consulter les résultats JSON :

```bash
jq '.' outputs/normalized.json
jq '.' outputs/correlated.json
```

Consulter le rapport final de priorisation :

```bash
cat outputs/priority.csv
```

Vérifier la conformité du code Python :

```bash
pycodestyle *.py
```

## Livrables attendus

Le projet doit générer automatiquement :

- Les vulnérabilités normalisées.
- Les résultats de corrélation entre scanners.
- L'analyse de couverture.
- Les résultats du triage des faux positifs.
- Les preuves de vérification sécurisée.
- La classification des vulnérabilités et leurs niveaux de confiance.
- Les scores environnementaux CVSS v3.1 et v4.0.
- Un rapport CSV final présentant les vulnérabilités classées par ordre de priorité.

Toutes les données d'évaluation doivent être produites par les scripts Python. Aucun fichier JSON ou CSV de résultat ne doit être rédigé manuellement.

## Conclusion

L'objectif de ce projet n'est pas simplement d'identifier les vulnérabilités possédant les scores CVSS les plus élevés.

Il s'agit de déterminer quelles vulnérabilités représentent réellement le plus grand danger pour Aurum Pay, en tenant compte des preuves techniques, de la criticité des actifs et du renseignement sur les menaces.

Une vulnérabilité présente sur un serveur décommissionné ne doit pas automatiquement passer avant une vulnérabilité moins sévère affectant la base de données qui traite les paiements.

**L'objectif final est de transformer des résultats de scanners en décisions de sécurité justifiées, compréhensibles et directement exploitables pour la remédiation.**
