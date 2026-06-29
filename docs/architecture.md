<div class="page-header" markdown>
# Architecture
Sources de données, flux ETL et destinations analytiques
</div>

## Flux de données

```mermaid
flowchart TD
    subgraph Sources["Sources de données"]
        MDB[(MongoDB\ncrawlserverapi_prod_copy)]
        PG[(PostgreSQL\nwebserver_prod_copy)]
    end

    subgraph Extract["EXTRACT"]
        MC["MongoConnector\nread_profiles()\nread_publications()"]
        PC["PostgresConnector\nread_schools()"]
    end

    subgraph Transform["TRANSFORM"]
        DC["DataCleaner\nclean_profiles()\nclean_publications()\nclean_schools()"]
        SM["SchoolMapper\nbuild_enriched_publications()"]
        KC["KPICalculator\ncompute_all()"]
    end

    subgraph Load["LOAD"]
        CSV["output/csv/\n8 fichiers .csv"]
        PGOUT[(PostgreSQL\nanalytics_kpi*)]
        MB["Dashboard\n(outil de visualisation)"]
    end

    MDB --> MC
    PG  --> PC
    MC  --> DC
    PC  --> DC
    DC  --> SM
    SM  --> KC
    KC  --> CSV
    KC  --> PGOUT
    PGOUT --> MB

    style Sources fill:#E3F2FD,stroke:#90CAF9
    style Extract fill:#E8EAF6,stroke:#9FA8DA
    style Transform fill:#EDE7F6,stroke:#CE93D8
    style Load fill:#E8F5E9,stroke:#A5D6A7
```

---

## Structure des dossiers

```
netethic-kpi-insight/
│
├── src/                        # Package principal
│   ├── config.py               # Configuration centralisée (.env)
│   ├── pipeline.py             # Orchestrateur principal
│   ├── connectors/
│   │   ├── mongo_connector.py
│   │   └── postgres_connector.py
│   ├── transformers/
│   │   ├── cleaner.py          # Nettoyage et normalisation
│   │   └── mapper.py           # Jointures multi-sources
│   └── analytics/
│       └── kpi_calculator.py   # Calcul des 8 KPIs
│
├── flows/                      # Orchestration Prefect
│   ├── scheduler.py            # Flow principal + CLI
│   ├── tasks.py                # 5 tasks Prefect
│   └── monitoring.py           # Hooks + journal des runs
│
├── scripts/                    # Pipeline standalone
│   ├── main.py                 # Point d'entrée principal
│   ├── config.py               # Alias vers src/config.py
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   └── logger.py
│
├── tests/                      # Tests pytest
│   ├── test_cleaner.py
│   ├── test_mapper.py
│   ├── test_kpi_calculator.py
│   ├── test_mongo_connector.py
│   ├── test_transform.py
│   ├── test_extract.py         # Tests intégration (marqués @integration)
│   └── test_load.py            # Tests intégration (marqués @integration)
│
├── docs/                       # Documentation MkDocs
├── output/csv/                 # 8 fichiers CSV générés
├── logs/                       # Logs horodatés + journal Prefect
├── run_pipeline.bat            # Script d'automatisation Windows
├── pytest.ini                  # Configuration pytest + marqueurs
├── .env                        # Credentials (non versionné)
├── mkdocs.yml
└── requirements.txt
```

---

## Sources de données

| Source | Type | Base | Contenu |
|---|---|---|---|
| MongoDB — `profile` | Collection | `crawlserverapi_prod_copy` | ~7 085 comptes réseaux sociaux |
| MongoDB — `publication` | Collection | `crawlserverapi_prod_copy` | ~51 802 publications |
| PostgreSQL — `schools_school` | Table | `webserver_prod_copy` | 24 établissements scolaires |

## Clés de jointure

```mermaid
erDiagram
    schools_school {
        int id PK
        string name
        string city
        string category
    }
    profile {
        ObjectId _id PK
        list school_id FK
        string url
        string type
        int nb_followers
    }
    publication {
        ObjectId _id PK
        ObjectId profile_id FK
        int likes
        int number_of_comments
        datetime created_at
    }

    schools_school ||--o{ profile : "id → school_id"
    profile ||--o{ publication : "_id → profile_id"
```

---

## Destinations

| Destination | Format | Contenu |
|---|---|---|
| PostgreSQL | 8 tables `analytics_kpi*` | Tables analytics, recréées à chaque run |
| `output/csv/` | 8 fichiers CSV | Export pour archivage et analyses ad-hoc |
| Dashboard | Visualisations | Outil de visualisation interactif (ex: Metabase, Power BI) |
| `docs/assets/` | 8 images PNG | Visuels statiques pour la documentation |

---

## CI/CD

```mermaid
flowchart LR
    push["git push\nmaster"] --> ci["GitLab CI\n.gitlab-ci.yml"]
    ci --> install["pip install\n-r requirements.txt"]
    install --> tests["pytest -m 'not integration'\n(tous fichiers, sans DB)"]
    tests -->|passed| pages["mkdocs build\n→ GitLab Pages"]
    tests -->|failed| fail["Pipeline échoue"]

    style pages fill:#E8F5E9,stroke:#A5D6A7
    style fail fill:#FFEBEE,stroke:#EF9A9A
```

!!! note "Tests CI vs tests locaux"
    Le CI exécute tous les tests **sauf ceux marqués `@integration`** (`-m "not integration"`).
    Les tests d'intégration (`test_extract`, `test_load`) nécessitent PostgreSQL et MongoDB — ils s'exécutent manuellement en local avec `python -m pytest tests/ -v`.
