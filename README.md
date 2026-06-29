# School Visibility Analytics

Système d'analyse exploratoire de la visibilité des établissements scolaires sur les réseaux sociaux et le web.

---

## Contexte

L'entreprise collecte des données brutes provenant des réseaux sociaux et du web, stockées dans MongoDB. Elle possède également des données internes sur les écoles et les élèves dans PostgreSQL. Ces données ne sont actuellement pas exploitées pour produire des analyses ou des indicateurs.

---

## Objectifs

- Analyser la visibilité des écoles sur les réseaux sociaux et le web
- Mesurer le volume de discussions
- Identifier les plateformes principales
- Produire des dashboards exploitables

---

## Sources de données

| Source | Technologie | Contenu |
|---|---|---|
| Source 1 | PostgreSQL | 24 écoles, référentiel des établissements |
| Source 2 | MongoDB | 3 484 comptes, 51 802 publications collectées |

### Jointures clés

```
schools_school.id  →  profile.school_id      (PostgreSQL → MongoDB)
profile._id        →  publication.profile_id  (MongoDB   → MongoDB)
```

---

## KPIs produits

| # | Indicateur | Description |
|---|---|---|
| 1 | Profils par école et plateforme | Nombre de comptes actifs par école et par réseau |
| 1b | Types de profils | Répartition officiel / non officiel |
| 2 | Volume de publications | Total des posts et engagement par plateforme |
| 3 | Top plateformes | Classement des réseaux par score composite |
| 4 | Évolution quotidienne | Publications par jour, plateforme et école |
| 5 | Taux de couverture | % d'écoles présentes sur chaque plateforme |
| 6 | Croissance mensuelle | Évolution mensuelle du volume de publications |
| 7 | Classement des écoles | Score global de présence digitale par établissement |

---

## Résultats

| Indicateur | Valeur |
|---|---|
| Établissements analysés | 24 |
| Comptes réseaux sociaux collectés | 3 484 |
| Publications collectées | 51 802 |
| Plateformes couvertes | 9 |
| Tables analytics produites | 8 |
| Tests automatisés | 155 |

---

## Installation

### 1. Cloner le projet

```bash
git clone <url-du-repo>
cd netethic-kpi-insight
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configurer des variables d'environnement

```bash
cp .env.example .env
# Remplir PG_PASSWORD, MONGO_USERNAME, MONGO_PASSWORD dans .env
```

### 4. Lancer Metabase

```bash
docker-compose up -d
# Accessible sur http://localhost:3000
```

---

## Utilisation

### Lancer le pipeline

```bash
python scripts/main.py
```

### Lancer les tests

```bash
python -m pytest tests/ -v
```

### Consulter la documentation

```bash
python -m mkdocs serve
# Accessible sur http://127.0.0.1:8000
```

---

## Orchestration & Monitoring

Le pipeline est orchestré automatiquement avec **Prefect**.

### Lancer le pipeline une seule fois

```bash
python flows/scheduler.py
```

### Déployer avec planification automatique

```bash
# Tous les jours à 6h (production)
python flows/scheduler.py --deploy --schedule daily-6am

# Tous les lundis à 6h
python flows/scheduler.py --deploy --schedule weekly-monday

# Toutes les 5 minutes (test)
python flows/scheduler.py --deploy --schedule test-5min
```

### Démarrer le dashboard Prefect

```bash
python -m prefect server start
# Accessible sur http://127.0.0.1:4200
```

### Rapport de suivi des exécutions

```bash
python flows/scheduler.py --monitoring
```

---

## Stack technique

| Composant | Technologie |
|---|---|
| Langage | Python 3.11+ |
| Base source 1 | PostgreSQL 14 |
| Base source 2 | MongoDB |
| Base analytics | PostgreSQL |
| Orchestration | Prefect 3 |
| Monitoring | monitoring.py (journal JSON) |
| Visualisation | Metabase (Docker) |
| Documentation | MkDocs Material |
| Tests | pytest |
| CI/CD | GitLab CI |
