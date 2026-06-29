<div class="page-header" markdown>
# Pipeline ETL
Extract → Transform → KPIs → Load — 4 étapes séquentielles sur PostgreSQL et MongoDB
</div>

## Vue d'ensemble

```mermaid
flowchart LR
    E["EXTRACT\nMongoDB + PostgreSQL"] --> T["TRANSFORM\nNettoyage + Enrichissement"]
    T --> K["KPIs\n8 indicateurs calculés"]
    K --> L["LOAD\nPostgreSQL + CSV"]

    style E fill:#E8EAF6,stroke:#9FA8DA
    style T fill:#EDE7F6,stroke:#CE93D8
    style K fill:#FFF8E1,stroke:#FFD54F
    style L fill:#E8F5E9,stroke:#A5D6A7
```

**Lancement :**

```bash
python flows/scheduler.py
```

---

## Étape 1 — Extract

=== "PostgreSQL"

    **Fonction :** `extract_schools(engine)`

    Lit la table `schools_school` depuis `webserver_prod_copy`.

    | Résultat | Valeur |
    |---|---|
    | Enregistrements | 24 établissements scolaires |
    | Colonnes clés | `id`, `name`, `city`, `category` |

=== "MongoDB — Profils"

    **Fonction :** `extract_profiles(db)`

    Lit la collection `profile` depuis `crawlserverapi_prod_copy`.

    | Résultat | Valeur |
    |---|---|
    | Documents | ~7 085 comptes réseaux sociaux |
    | Colonnes clés | `_id`, `school_id`, `url`, `type`, `nb_followers` |

=== "MongoDB — Publications"

    **Fonction :** `extract_posts(db)`

    Lit la collection `publication` depuis `crawlserverapi_prod_copy`.

    | Résultat | Valeur |
    |---|---|
    | Documents | ~51 802 publications |
    | Colonnes clés | `_id`, `profile_id`, `likes`, `number_of_comments`, `created_at` |

---

## Étape 2 — Transform

### Nettoyage — `DataCleaner`

`src/transformers/cleaner.py`

| Méthode | Opérations principales |
|---|---|
| `clean_profiles(df)` | Explosion `school_id`, détection plateforme depuis URL, normalisation type |
| `clean_publications(df)` | Conversion likes/commentaires, parsing dates, détection plateforme |
| `clean_schools(df)` | Déduplication, normalisation nom/ville/type |

Règles de normalisation :

| Valeur brute | Valeur normalisée |
|---|---|
| `individual`, `individuel` | `Individuel` |
| `official`, `officiel` | `Officiel` |
| `0`, `nan`, vide | `Non renseigné` |
| Plateforme inconnue | Supprimé |

### Enrichissement — `SchoolMapper`

`src/transformers/mapper.py`

```python
df_enriched = mapper.build_enriched_publications(df_pubs, df_profiles, df_schools)
```

Chaque publication est enrichie avec : `school_id`, `school_name`, `school_city`, `plateforme`.

---

## Étape 3 — KPIs

`src/analytics/kpi_calculator.py`

| KPI | Description | Table produite |
|---|---|---|
| **KPI 1** | Profils actifs par école et plateforme | `analytics_kpi1_profils` |
| **KPI 1b** | Répartition officiel / non officiel | `analytics_kpi1b_types_profils` |
| **KPI 2** | Volume et engagement par plateforme | `analytics_kpi2_messages` |
| **KPI 3** | Classement plateformes (score composite) | `analytics_kpi3_top_plateformes` |
| **KPI 4** | Évolution quotidienne des publications | `analytics_kpi4_evolution` |
| **KPI 5** | Taux de couverture par plateforme | `analytics_kpi5_couverture` |
| **KPI 6** | Croissance mensuelle des publications | `analytics_kpi6_croissance` |
| **KPI 7** | Classement des écoles (score présence) | `analytics_kpi7_classement_ecoles` |

---

## Étape 4 — Load

=== "PostgreSQL"

    8 tables `analytics_kpi*` recréées à chaque run (`if_exists='replace'`).

    ```python
    load_postgres(kpis, engine)
    ```

    !!! success "Fallback automatique"
        Si PostgreSQL est indisponible, les KPIs sont exportés en CSV dans `output/csv_fallback/`.

=== "CSV"

    8 fichiers dans `output/csv/`, un par KPI.

    | Fichier | Contenu |
    |---|---|
    | `kpi1_profils.csv` | Profils par école |
    | `kpi2_messages.csv` | Volume par plateforme |
    | `kpi7_classement.csv` | Classement des écoles |
    | … | … |

---

## Gestion des erreurs

Toutes les étapes sont protégées par `try/except`. En cas d'échec :

- L'erreur est loggée avec le message exact
- Une exception typée est levée (`ConnectionError`, `KeyError`, `ValueError`)
- Le pipeline s'arrête proprement sans données corrompues

---

## Tests

```bash
# Tous les tests unitaires (sans base de données)
python -m pytest tests/ -m "not integration" -v

# Tous les tests y compris intégration (nécessite PostgreSQL + MongoDB)
python -m pytest tests/ -v
```
