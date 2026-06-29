# Documentation

**Projet :** Netethic KPI Insight  
**Auteur :** Axone Data  
**Date :** Avril 2026  
**Version :** 1.0  

---

## Guide de reprise rapide

Si vous reprenez ce projet, voici les 5 choses essentielles à savoir :

| Étape | Action | Fichier/Commande |
|---|---|---|
| 1 | Copier les credentials | `.env.example` → `.env` (remplir les mots de passe) |
| 2 | Installer les dépendances | `pip install -r requirements.txt` |
| 3 | Lancer le pipeline une fois | `python scheduler.py` |
| 4 | Vérifier les résultats | Dossier `output/csv/` — 8 fichiers CSV |
| 5 | Consulter les logs | `python monitoring.py` |

**Ce que fait le pipeline en une phrase :** Il se connecte à PostgreSQL et MongoDB, calcule 8 indicateurs de présence digitale des écoles sur les réseaux sociaux, et stocke les résultats en base et en CSV.

**Si quelque chose ne marche pas :**
- Erreur de connexion → vérifier les valeurs dans `.env`
- Pipeline plante → consulter `logs/run_history.json`
- 3 échecs consécutifs → une alerte s'affiche automatiquement dans le terminal

---

## Outils utilisés

| Outil | Rôle | Version |
|---|---|---|
| **Python** | Langage principal du projet | 3.11+ |
| **pandas** | Manipulation et transformation des données | — |
| **SQLAlchemy + psycopg2** | Connexion et écriture PostgreSQL | — |
| **PyMongo** | Connexion et lecture MongoDB | — |
| **PostgreSQL** | Base source (référentiel écoles) + base de destination (KPIs) | 14 |
| **MongoDB** | Base source (profils et publications réseaux sociaux) | — |
| **Prefect 3** | Orchestration du pipeline, planification cron, retry automatique | 3.x |
| **Metabase** | Outil de visualisation des KPIs (Dashboard interactif) | Docker |
| **Docker / docker-compose** | Lancer Metabase en local | — |
| **pytest** | Tests automatisés (155 tests) | — |
| **MkDocs Material** | Documentation du projet (ce site) | — |
| **GitLab CI** | Intégration continue — tests + déploiement de la doc | — |

> **Note :** L'outil de visualisation (Metabase) peut être remplacé par Power BI ou tout autre outil compatible PostgreSQL. Seule la connexion à la base `analytics_kpi*` est nécessaire.

---

## Table des matières

1. [Description du projet](#1-description-du-projet)
2. [Architecture générale](#2-architecture-generale)
3. [Sources de données](#3-sources-de-donnees)
4. [Connecteurs](#4-connecteurs)
5. [Transformation des données](#5-transformation-des-donnees)
6. [Calcul des KPIs](#6-calcul-des-kpis)
7. [Chargement des résultats](#7-chargement-des-resultats)
8. [Orchestration avec Prefect](#8-orchestration-avec-prefect)
9. [Monitoring](#9-monitoring)
10. [Gestion des échecs](#10-gestion-des-echecs)
11. [Dashboard Prefect](#11-dashboard-prefect)
12. [Structure des fichiers](#12-structure-des-fichiers)
13. [Variables d'environnement](#13-variables-denvironnement)
14. [Commandes utiles](#14-commandes-utiles)
15. [Résultats obtenus](#15-resultats-obtenus)

---

## 1. Description du projet

School Analytics est un pipeline de données automatisé qui analyse la visibilité numérique des écoles sur les réseaux sociaux.

**Objectif :** Mesurer et comparer la présence digitale de 24 établissements scolaires sur les plateformes Facebook, Instagram, Twitter/X, LinkedIn, YouTube, TikTok et autres.

Ce projet répond aux questions suivantes :

- Quelles écoles sont les plus actives sur les réseaux sociaux ?
- Quelles plateformes sont les plus utilisées ?
- Comment évolue le volume de publications dans le temps ?
- Quel est le taux de couverture de chaque plateforme ?
- Quelle école a la meilleure présence numérique globale ?

Le pipeline est exécuté automatiquement tous les jours à 6h00 grâce à **Prefect**, et les résultats sont visualisés dans un **Dashboard** (Metabase ou tout autre outil de visualisation).

---

## 2. Architecture générale

Le projet suit une architecture **ETL** (Extract, Transform, Load) :

```
SOURCES DE DONNÉES
──────────────────
PostgreSQL (24 écoles)          MongoDB (7 085 profils + 51 802 publications)
        │                                        │
        └────────────────┬────────────────────────┘
                         │
                         ▼
            ┌────────────────────────┐
            │   EXTRACTION           │
            │   ConnecteurPostgres   │
            │   ConnecteurMongo      │
            └────────────┬───────────┘
                         │
                         ▼
            ┌────────────────────────┐
            │   TRANSFORMATION       │
            │   Nettoyage            │
            │   Enrichissement       │
            └────────────┬───────────┘
                         │
                         ▼
            ┌────────────────────────┐
            │   CALCUL DES KPIs      │
            │   8 indicateurs        │
            └────┬───────────────┬───┘
                 │               │
                 ▼               ▼
        ┌──────────────┐ ┌──────────────┐
        │  Export CSV  │ │  PostgreSQL  │
        │ output/csv/  │ │  8 tables    │
        └──────────────┘ └──────┬───────┘
                                │
                                ▼
                        ┌──────────────┐
                        │   Metabase   │
                        │ localhost:   │
                        │    3000      │
                        └──────────────┘
```

L'ensemble est orchestré par **Prefect** :

```
scheduler.py   →  planification cron (6h/jour) + retry automatique
monitoring.py  →  journal des runs + rapport de suivi + alertes
```

---

## 3. Sources de données

### Base PostgreSQL

| Paramètre | Valeur |
|---|---|
| Serveur | 10.45.0.2:30500 |
| Base | webserver_prod_copy |
| Table | schools_school |

Contenu : référentiel des 24 établissements scolaires.

Colonnes extraites :

| Colonne source | Colonne renommée | Description |
|---|---|---|
| `id` | `school_id` | Identifiant unique |
| `name` | `school_name` | Nom de l'établissement |
| `city` | `school_city` | Ville |
| `category` | `school_type` | Type d'établissement |
| `website` | `school_website` | Site web |
| `phone` | `school_phone` | Téléphone |
| `latitude` | `latitude` | Coordonnée géographique |
| `longitude` | `longitude` | Coordonnée géographique |

### Base MongoDB

| Paramètre | Valeur |
|---|---|
| Serveur | 10.45.0.2:30596 |
| Base | crawlserverapi_prod_copy |
| Collections utilisées | `profile`, `publication` |

**Collection `profile`** (7 085 documents) :

| Champ | Description |
|---|---|
| `_id` | Identifiant unique du profil |
| `url` | URL du profil sur la plateforme |
| `type` | Type de profil (officiel / non officiel) |
| `school_id` | Lien vers l'école associée |
| `nb_followers` | Nombre d'abonnés |

**Collection `publication`** (51 802 documents) :

| Champ | Description |
|---|---|
| `_id` | Identifiant unique |
| `profile_id` | Lien vers le profil auteur |
| `likes` | Nombre de likes |
| `number_of_comments` | Nombre de commentaires |
| `url` | URL de la publication |
| `created_at` | Date de création |

---

## 4. Connecteurs

Les connecteurs sont des classes Python qui gèrent la connexion aux bases de données et la lecture des données. Ils se trouvent dans `src/connectors/`.

### 4.1 PostgresConnector

**Fichier :** `src/connectors/postgres_connector.py`  
**Librairie :** SQLAlchemy + psycopg2

Ce connecteur utilise SQLAlchemy pour se connecter à PostgreSQL et convertir les résultats en DataFrames pandas.

| Méthode | Description |
|---|---|
| `connect()` | Initialise le moteur SQLAlchemy |
| `test_connection()` | Vérifie que la connexion fonctionne |
| `read_schools()` | Extrait les 24 écoles |
| `write_table(df, table)` | Écrit un DataFrame en base (mode replace) |

La connexion est construite automatiquement depuis les variables d'environnement :

```python
PG_URL = "postgresql+psycopg2://user:password@10.45.0.2:30500/webserver_prod_copy"
```

!!! info "Mode replace"
    `write_table()` utilise le mode `replace` : à chaque exécution, les tables KPI sont entièrement remplacées par les nouvelles données.

### 4.2 MongoConnector

**Fichier :** `src/connectors/mongo_connector.py`  
**Librairie :** PyMongo

Ce connecteur utilise PyMongo pour se connecter à MongoDB et convertir les documents en DataFrames pandas.

| Méthode | Description |
|---|---|
| `connect()` | Initialise le client MongoDB |
| `test_connection()` | Retourne le nombre de collections |
| `read_profiles()` | Extrait les profils des écoles |
| `read_publications()` | Extrait les publications |

Filtre appliqué lors de la lecture des profils :

```python
query = {"school_id": {"$exists": True, "$not": {"$size": 0}}}
```

Seuls les profils ayant un `school_id` sont extraits, pour éviter de charger des profils non rattachés à une école.

---

## 5. Transformation des données

La transformation est effectuée par deux classes dans `src/transformers/`.

### 5.1 DataCleaner — `src/transformers/cleaner.py`

**Nettoyage des écoles (`clean_schools`)** :

- Suppression des doublons
- Suppression des lignes avec valeurs nulles critiques
- Normalisation des noms de colonnes

Résultat : **24 écoles propres**

**Nettoyage des profils (`clean_profiles`)** :

- Suppression des doublons
- Extraction de la plateforme depuis l'URL du profil
- Filtrage des profils dont la plateforme est inconnue

Mapping des plateformes :

| Domaine URL | Plateforme affichée |
|---|---|
| `facebook.com` | Facebook |
| `instagram.com` | Instagram |
| `twitter.com` / `x.com` | Twitter/X |
| `linkedin.com` | LinkedIn |
| `youtube.com` / `youtu.be` | YouTube |
| `tiktok.com` | TikTok |
| `snapchat.com` | Snapchat |
| `pinterest.com` | Pinterest |
| `threads.com` / `threads.net` | Threads |
| `twitch.tv` | Twitch |
| `reddit.com` | Reddit |

Résultat : **6 639 profils propres** (sur 7 085 extraits)

**Nettoyage des publications (`clean_publications`)** :

- Conversion des dates (`created_at` → `jour_collecte`, `mois_collecte`)
- Normalisation des likes et commentaires
- Suppression des doublons

Résultat : **51 802 publications propres**

### 5.2 SchoolMapper — `src/transformers/mapper.py`

**Enrichissement (`build_enriched_publications`)** :

Jointure des trois sources pour créer un dataset unifié :

```
publications  →  jointure sur profile_id  →  profils
profils       →  jointure sur school_id   →  écoles
```

Résultat : **39 930 lignes enrichies** contenant :

- Nom et ville de l'école
- Plateforme
- Nombre de likes et commentaires
- Date de publication

---

## 6. Calcul des KPIs

**Fichier :** `src/analytics/kpi_calculator.py`  
**Classe :** `KPICalculator`

8 KPIs sont calculés et stockés dans des tables PostgreSQL.

### KPI 1 — Profils par école et plateforme

**Table :** `analytics_kpi1_profils` (84 lignes)

Compte le nombre de profils actifs par école et par plateforme.

**Colonnes :** `school_name`, `school_city`, `plateforme`, `nb_profils`

**Question :** Combien de profils chaque école a-t-elle sur chaque réseau ?

---

### KPI 1b — Types de profils

**Table :** `analytics_kpi1b_types_profils` (1 ligne)

Répartition des profils par type (officiel / non officiel).

**Colonnes :** `type_profil`, `nb_profils`, `pct`

**Question :** Quelle proportion des profils sont officiels ?

---

### KPI 2 — Volume de messages par plateforme

**Table :** `analytics_kpi2_messages` (9 lignes)

Volume total de publications, likes et commentaires par plateforme.

**Colonnes :** `plateforme`, `nb_messages`, `total_likes`, `total_comments`

**Question :** Sur quelle plateforme publie-t-on le plus ?

---

### KPI 3 — Top plateformes par score composite

**Table :** `analytics_kpi3_top_plateformes` (9 lignes)

Classement des plateformes par score calculé ainsi :

```
Score = 50% × volume de messages
      + 30% × engagement (likes + commentaires)
      + 20% × engagement par message
```

**Colonnes :** `rang`, `plateforme`, `score`, `nb_messages`, `engagement`, `eng_par_msg`

**Question :** Quelle est la plateforme la plus performante globalement ?

---

### KPI 4 — Évolution quotidienne des publications

**Table :** `analytics_kpi4_evolution` (1 787 lignes)

Nombre de publications par jour, plateforme et école.

**Colonnes :** `date_collecte`, `plateforme`, `nom_ecole`, `nb_messages`

**Question :** Comment évolue l'activité dans le temps ?

---

### KPI 5 — Taux de couverture par plateforme

**Table :** `analytics_kpi5_couverture` (8 lignes)

Pourcentage des 24 écoles présentes sur chaque plateforme.

**Colonnes :** `plateforme`, `nb_ecoles_presentes`, `taux_couverture_pct`

**Question :** Quelle plateforme touche le plus d'écoles différentes ?

---

### KPI 6 — Croissance mensuelle des publications

**Table :** `analytics_kpi6_croissance` (22 lignes)

Taux de croissance mensuel du nombre de publications.

**Colonnes :** `mois`, `nb_messages`, `taux_croissance_pct`

**Question :** La production de contenu augmente-t-elle dans le temps ?

!!! note "Règles appliquées"
    - Les mois avec moins de 10 publications sont exclus.
    - Le taux est plafonné à ±500% pour éviter les valeurs aberrantes.

---

### KPI 7 — Classement des écoles par présence digitale

**Table :** `analytics_kpi7_classement_ecoles` (24 lignes)

Score composite de présence digitale par école :

```
Score = 25% × nombre de profils
      + 20% × nombre de plateformes utilisées
      + 20% × nombre d'abonnés
      + 20% × nombre de publications
      + 15% × nombre de likes
```

**Colonnes :** `nom_ecole`, `ville`, `score_presence`, `nb_profils`, `nb_plateformes`, `nb_abonnes`, `nb_publications`, `total_likes`

**Question :** Quelle école a la meilleure présence numérique globale ?

---

## 7. Chargement des résultats

Les 8 KPIs sont chargés de deux manières.

### Export CSV

Dossier : `output/csv/`

| Fichier | KPI |
|---|---|
| `analytics_kpi1_profils.csv` | Profils par école et plateforme |
| `analytics_kpi1b_types_profils.csv` | Types de profils |
| `analytics_kpi2_messages.csv` | Volume de messages |
| `analytics_kpi3_top_plateformes.csv` | Top plateformes |
| `analytics_kpi4_evolution.csv` | Évolution quotidienne |
| `analytics_kpi5_couverture.csv` | Taux de couverture |
| `analytics_kpi6_croissance.csv` | Croissance mensuelle |
| `analytics_kpi7_classement_ecoles.csv` | Classement des écoles |

### Chargement PostgreSQL

Les mêmes données sont écrites dans des tables PostgreSQL avec le mode **replace** : chaque exécution remplace complètement les données précédentes.

---

## 8. Orchestration avec Prefect

**Fichier :** `scheduler.py`

Prefect est un outil Python d'orchestration de pipelines. Il permet de planifier, surveiller et gérer les exécutions automatiques du pipeline.

### Concepts Prefect utilisés

**`@task`** : Chaque étape du pipeline devient une task indépendante avec ses propres logs, son statut, et ses paramètres de retry.

**`@flow`** : L'ensemble du pipeline qui enchaîne les tasks dans l'ordre.

**`serve()`** : Active la planification cron et maintient le flow en écoute.

### Les 6 tasks du pipeline

| Task | Rôle | Retries | Délai |
|---|---|---|---|
| `task_connect` | Connexion PostgreSQL + MongoDB | 3 | 30s |
| `task_extract` | Extraction des données brutes | 2 | 60s |
| `task_transform` | Nettoyage et enrichissement | 0 | — |
| `task_compute_kpis` | Calcul des 8 KPIs | 0 | — |
| `task_export_csv` | Export en fichiers CSV | 0 | — |
| `task_load_postgres` | Chargement en base PostgreSQL | 2 | 30s |

### Planifications disponibles

| Nom | Expression cron | Description |
|---|---|---|
| `daily-6am` | `0 6 * * *` | Tous les jours à 06h00 |
| `weekly-monday` | `0 6 * * 1` | Tous les lundis à 06h00 |
| `every-30min` | `*/30 * * * *` | Toutes les 30 minutes |
| `test-5min` | `*/5 * * * *` | Toutes les 5 minutes (test) |

**Lire une expression cron :**

```
0  6  *  *  *
│  │  │  │  └─ jour de la semaine (0=dimanche, 1=lundi...)
│  │  │  └──── mois (* = tous)
│  │  └─────── jour du mois (* = tous)
│  └────────── heure (6 = 6h00)
└───────────── minute (0 = pile)
```

### Serveur temporaire vs serveur dédié

| Mode | Commande | Usage |
|---|---|---|
| **Temporaire** | `python scheduler.py` | Tests ponctuels — historique non conservé |
| **Dédié** | `python -m prefect server start` | Production — historique persisté, dashboard permanent |

Pour connecter le pipeline au serveur dédié :

```bash
python -m prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"
```

---

## 9. Monitoring

**Fichier :** `monitoring.py`  
**Journal :** `logs/run_history.json`

### Journal des runs

À chaque exécution, une entrée est ajoutée dans `run_history.json` :

```json
{
  "timestamp":  "2026-04-21T10:22:06",
  "status":     "success",
  "duration_s": 8.4,
  "details":    { "flow_run_id": "abc123" }
}
```

Les statuts possibles : `success`, `failure`, `cancelled`.

Le journal conserve les **100 dernières entrées** au maximum.

### Hooks Prefect

Les hooks sont des fonctions appelées automatiquement par Prefect lorsque le pipeline change d'état :

```python
@flow(
    on_completion=[on_flow_completion],    # déclenché à chaque succès
    on_failure=[on_flow_failure],          # déclenché à chaque échec
    on_cancellation=[on_flow_cancellation] # déclenché si annulé
)
```

| Hook | Action |
|---|---|
| `on_flow_completion` | Enregistre `"success"` dans le journal |
| `on_flow_failure` | Enregistre `"failure"` + déclenche une alerte console |
| `on_flow_cancellation` | Enregistre `"cancelled"` |

### Rapport de suivi

```bash
python monitoring.py              # rapport global
python monitoring.py --last 20    # rapport sur les 20 derniers runs
python monitoring.py --history 10 # historique des 10 derniers runs
python monitoring.py --reset      # réinitialiser le journal
```

Exemple de sortie :

```
==================================================
  RAPPORT DE SUIVI — School Analytics
==================================================
  Runs total        : 22
  Succès            : 22
  Échecs            : 0
  Taux de succès    : 100.0%
  Durée moyenne     : 8.4s
  Dernier run       : 2026-04-21T10:22:06
  Statut dernier    : SUCCESS
  Durée dernier     : 8.4s
==================================================
```

---

## 10. Gestion des échecs

Trois niveaux de protection sont implémentés.

### Niveau 1 — Retry automatique

Si une task échoue, Prefect réessaye automatiquement avant de déclarer l'échec définitif.

```
Tentative 1 → échec → attend 30s
Tentative 2 → échec → attend 30s
Tentative 3 → échec → attend 30s
Tentative 4 → ÉCHEC DÉFINITIF → Niveau 2
```

### Niveau 2 — Fallback CSV automatique

Si PostgreSQL est toujours indisponible après tous les retries, le pipeline **ne s'arrête pas**. Il sauvegarde automatiquement les KPIs dans :

```
output/csv_fallback/<horodatage>/
    analytics_kpi1_profils.csv
    analytics_kpi2_messages.csv
    ...
```

```python
try:
    task_load_postgres(kpis, pg)   # essaye PostgreSQL
except Exception:
    task_fallback_csv(kpis)        # sauvegarde CSV de secours
```

!!! warning "Action manuelle requise"
    Les CSV de secours devront être chargés manuellement en base une fois PostgreSQL rétabli.

### Niveau 3 — Escalade d'alerte

Si **3 échecs consécutifs** sont détectés dans l'historique, une alerte escalade s'affiche :

```
============================================================
  ESCALADE : 3 echecs consecutifs detectes !
  Verifiez les connexions PostgreSQL et MongoDB.
  Consultez les logs dans : logs/run_history.json
============================================================
```

Le seuil est configurable dans `scheduler.py` :

```python
MAX_ECHECS_CONSECUTIFS = 3
```

---

## 11. Dashboard Prefect

Interface web pour surveiller visuellement toutes les exécutions du pipeline.

**Démarrage :**

```bash
# Terminal 1 — laisser tourner en permanence
python -m prefect server start

# Terminal 2 — lancer le pipeline
python scheduler.py
```

**Accès :** [http://127.0.0.1:4200](http://127.0.0.1:4200)

| Section | Contenu |
|---|---|
| **Tableau de bord** | Histogramme des runs — barres vertes = succès |
| **Parcours (Runs)** | Liste des exécutions avec durée et statut |
| **Écoulements** | Configuration du flow `school-analytics-pipeline` |
| **Déploiements** | Planification cron active |

!!! success "Résultats obtenus"
    - 22 runs exécutés
    - 132 tasks complétées
    - **100% de taux de réussite**
    - 0 erreur, 0 plantage

---

## 12. Structure des fichiers

```
netethic-kpi-insight/
│
├── scheduler.py              ← orchestration Prefect + planification
├── monitoring.py             ← journal des runs + rapport + alertes
│
├── src/
│   ├── config.py             ← configuration centrale (credentials, poids KPI)
│   ├── pipeline.py           ← pipeline ETL original (sans Prefect)
│   ├── connectors/
│   │   ├── postgres_connector.py  ← connexion et lecture/écriture PostgreSQL
│   │   └── mongo_connector.py     ← connexion et lecture MongoDB
│   ├── transformers/
│   │   ├── cleaner.py        ← nettoyage des données
│   │   └── mapper.py         ← jointures et enrichissement
│   └── analytics/
│       └── kpi_calculator.py ← calcul des 8 KPIs
│
├── scripts/                  ← version originale du pipeline (scripts séparés)
│   ├── main.py
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   ├── config.py
│   └── logger.py
│
├── tests/                    ← tests unitaires pytest
│
├── output/
│   ├── csv/                  ← exports CSV des 8 KPIs
│   └── csv_fallback/         ← sauvegardes de secours (si PostgreSQL indisponible)
│
├── logs/
│   └── run_history.json      ← journal de toutes les exécutions Prefect
│
├── docs/                     ← documentation MkDocs
├── notebooks/                ← notebooks Jupyter d'exploration
├── .env                      ← credentials (non versionné)
├── requirements.txt          ← dépendances Python
├── docker-compose.yml        ← MongoDB + Metabase (développement local)
└── .gitlab-ci.yml            ← CI/CD GitLab
```

---

## 13. Variables d'environnement

Les credentials sont stockés dans le fichier `.env` à la racine du projet. Ce fichier n'est **jamais** versionné dans Git.

```env
# PostgreSQL
PG_HOST=10.45.0.2
PG_PORT=30500
PG_USER=postgres
PG_PASSWORD=votre_mot_de_passe
PG_DATABASE=webserver_prod_copy

# MongoDB
MONGO_HOST=10.45.0.2
MONGO_PORT=30596
MONGO_USERNAME=votre_utilisateur
MONGO_PASSWORD=votre_mot_de_passe
MONGO_DATABASE=crawlserverapi_prod_copy
MONGO_AUTH_SRC=admin
```

---

## 14. Commandes utiles

```bash
# Installation des dépendances
pip install -r requirements.txt

# Lancer le pipeline une seule fois
python scheduler.py

# Déployer avec planification quotidienne à 6h
python scheduler.py --deploy --schedule daily-6am

# Déployer avec planification hebdomadaire (lundi)
python scheduler.py --deploy --schedule weekly-monday

# Déployer toutes les 30 minutes
python scheduler.py --deploy --schedule every-30min

# Déployer en mode test (toutes les 5 minutes)
python scheduler.py --deploy --schedule test-5min

# Déclencher manuellement un run planifié
python -m prefect deployment run 'school-analytics-pipeline/daily-6am'

# Démarrer le dashboard Prefect (laisser le terminal ouvert)
python -m prefect server start

# Connecter le pipeline au serveur dédié
python -m prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"

# Rapport de suivi global
python monitoring.py

# Rapport sur les 20 derniers runs
python monitoring.py --last 20

# Historique des 10 derniers runs
python monitoring.py --history 10

# Réinitialiser le journal
python monitoring.py --reset

# Lancer les tests unitaires
python -m pytest tests/ -v

# Démarrer l'outil de visualisation (Dashboard)
docker-compose up
# Accès : http://localhost:3000
```

---

## 15. Résultats obtenus

### Données traitées

| Source | Volume |
|---|---|
| Écoles extraites de PostgreSQL | 24 |
| Profils extraits de MongoDB | 7 085 (6 639 après nettoyage) |
| Publications extraites de MongoDB | 51 802 |
| Lignes dans le dataset enrichi | 39 930 |
| KPIs calculés | 8 |

### Performance du pipeline

| Métrique | Valeur |
|---|---|
| Durée moyenne d'exécution | 8 à 10 secondes |
| Runs exécutés lors des tests | 22 |
| Tasks complétées | 132 |
| Taux de réussite | **100%** |
| Erreurs | 0 |

### Avant / Après la semaine de travail

| Avant | Après |
|---|---|
| Lancement manuel uniquement | Cron automatique (6h par jour) |
| Pas de retry en cas d'échec | 3 niveaux de protection |
| Pas de logs centralisés | Journal + rapport de suivi |
| Pas de dashboard | Prefect UI (127.0.0.1:4200) |
| Arrêt total si PostgreSQL plante | Fallback CSV automatique |
| Pas d'alerte | Alerte console + escalade si 3 échecs |
