<div class="page-header" markdown>
# Configuration
Variables d'environnement, constantes et paramètres du pipeline — `src/config.py`
</div>

!!! warning "Sécurité"
    Le fichier `.env` est listé dans `.gitignore` et ne doit **jamais** être commité dans le dépôt.

## Fichier `.env`

Créez un fichier `.env` à la racine du projet :

```env title=".env"
# ── PostgreSQL ──────────────────────────────────
PG_HOST=10.45.0.2
PG_PORT=30500
PG_USER=postgres
PG_PASSWORD=votre_mot_de_passe
PG_DATABASE=webserver_prod_copy

# ── MongoDB ─────────────────────────────────────
MONGO_HOST=10.45.0.2
MONGO_PORT=30596
MONGO_USERNAME=votre_utilisateur
MONGO_PASSWORD=votre_mot_de_passe
MONGO_DATABASE=crawlserverapi_prod_copy
MONGO_AUTH_SRC=admin
```

---

## Connexions

=== "PostgreSQL"

    | Constante | Type | Valeur par défaut |
    |---|---|---|
    | `PG_HOST` | `str` | `10.45.0.2` |
    | `PG_PORT` | `int` | `30500` |
    | `PG_USER` | `str` | `postgres` |
    | `PG_PASSWORD` | `str` | `""` |
    | `PG_DATABASE` | `str` | `webserver_prod_copy` |
    | `PG_TIMEOUT` | `int` | `10` secondes |
    | `PG_URL` | `str` | *(construit automatiquement)* |

=== "MongoDB"

    | Constante | Type | Valeur par défaut |
    |---|---|---|
    | `MONGO_HOST` | `str` | `10.45.0.2` |
    | `MONGO_PORT` | `int` | `30596` |
    | `MONGO_USERNAME` | `str` | `""` |
    | `MONGO_PASSWORD` | `str` | `""` |
    | `MONGO_DATABASE` | `str` | `crawlserverapi_prod_copy` |
    | `MONGO_AUTH_SRC` | `str` | `admin` |
    | `MONGO_TIMEOUT` | `int` | `5000` ms |
    | `MONGO_URI` | `str` | *(construit automatiquement)* |

=== "Collections MongoDB"

    | Constante | Collection |
    |---|---|
    | `COLLECTION_PROFILE` | `profile` |
    | `COLLECTION_PUBLICATION` | `publication` |
    | `COLLECTION_MEDIA` | `media` |
    | `COLLECTION_COMMENT` | `comment` |
    | `COLLECTION_DOMAIN` | `domain` |

---

## Tables analytics PostgreSQL

```python
ANALYTICS_TABLES = {
    "kpi1_profils":         "analytics_kpi1_profils",
    "kpi1b_types":          "analytics_kpi1b_types_profils",
    "kpi2_messages":        "analytics_kpi2_messages",
    "kpi3_top_plateformes": "analytics_kpi3_top_plateformes",
    "kpi4_evolution":       "analytics_kpi4_evolution",
    "kpi5_couverture":      "analytics_kpi5_couverture",
    "kpi6_croissance":      "analytics_kpi6_croissance",
    "kpi7_classement":      "analytics_kpi7_classement_ecoles",
}
```

---

## Mapping des plateformes

| Domaine | Plateforme |
|---|---|
| `facebook.com` | Facebook |
| `instagram.com` | Instagram |
| `twitter.com` / `x.com` | Twitter/X |
| `linkedin.com` | LinkedIn |
| `youtube.com` | YouTube |
| `tiktok.com` | TikTok |
| `snapchat.com` | Snapchat |
| `threads.net` | Threads |
| *(non reconnu)* | Supprimé |

---

## Poids des scores

=== "KPI 3 — Top plateformes"

    | Critère | Poids |
    |---|---|
    | Volume de messages | `0.50` |
    | Engagement total | `0.30` |
    | Engagement par message | `0.20` |

=== "KPI 7 — Score école"

    | Critère | Poids |
    |---|---|
    | Nombre de profils | `0.25` |
    | Nombre de plateformes | `0.20` |
    | Nombre d'abonnés | `0.20` |
    | Nombre de publications | `0.20` |
    | Nombre de likes | `0.15` |

---

## Paramètres pipeline

```python
PIPELINE_CONFIG = {
    # Traitement
    "batch_size":               10000,
    "top_plateformes":          10,
    # Chemins
    "output_dir":               "output/csv",
    "fallback_dir":             "output/csv_fallback",
    "export_dir":               "output",
    "log_dir":                  "logs",
    "history_file":             "logs/run_history.json",
    # Logs
    "log_level":                "INFO",
    "max_history":              100,
    # Export
    "export_csv":               True,
    "export_postgres":          True,
    "export_reports":           True,
    # Monitoring
    "max_consecutive_failures": 3,
    # KPI 6
    "kpi6_min_publications":    10,
    "kpi6_growth_clip":         500,
}
```

---

## Import dans le code

```python
from src.config import (
    PG_URL, MONGO_URI,
    COLLECTION_PROFILE,
    ANALYTICS_TABLES,
    PLATFORM_MAPPING,
    PIPELINE_CONFIG,
)
```
