<div class="page-header" markdown>
# Orchestration Prefect
Planification automatique, gestion des runs et commandes CLI — `flows/scheduler.py`
</div>

**Fichier :** `flows/scheduler.py`

Le scheduler orchestre l'exécution automatique du pipeline ETL grâce à [Prefect](https://www.prefect.io/), un outil Python d'orchestration de workflows.

---

## Pourquoi Prefect ?

| Besoin | Solution Prefect |
|---|---|
| Lancer automatiquement à heure fixe | Planification cron |
| Savoir si l'exécution a réussi | Statuts par task et par flow |
| Recommencer si ça plante | Retry automatique |
| Visualiser les runs | Dashboard web |

---

## Concepts utilisés

### `@task`
Une étape indépendante du pipeline. Chaque task a ses propres logs, son statut, et peut être relancée individuellement.

### `@flow`
L'ensemble du pipeline — il enchaîne les tasks dans l'ordre et coordonne leur exécution.

### `serve()`
Active la planification cron et maintient le flow en écoute des prochaines exécutions.

---

## Les 5 tasks du pipeline

```python
connect()        # Connexion PostgreSQL + MongoDB
extract()        # Extraction des données brutes
transform()      # Nettoyage et enrichissement
compute_kpis()   # Calcul des 8 KPIs
load_postgres()  # Chargement en base PostgreSQL
fallback()       # Export CSV de secours si PostgreSQL échoue
```

### Paramètres de retry par task

| Task | Retries | Délai |
|---|---|---|
| `connect` | 3 | 30 secondes |
| `extract` | 2 | 60 secondes |
| `load_postgres` | 2 | 30 secondes |
| `transform`, `compute_kpis` | 0 | — |

!!! info "Pourquoi pas de retry sur transform et compute ?"
    Ces tasks opèrent uniquement sur des DataFrames en mémoire. Elles ne dépendent pas du réseau — si elles échouent, c'est un bug à corriger, pas une erreur transitoire.

---

## Planifications disponibles

| Nom | Expression cron | Description |
|---|---|---|
| `daily-6am` | `0 6 * * *` | Tous les jours à 06h00 |
| `weekly-monday` | `0 6 * * 1` | Tous les lundis à 06h00 |
| `every-30min` | `*/30 * * * *` | Toutes les 30 minutes |
| `test-5min` | `*/5 * * * *` | Toutes les 5 minutes (test) |

### Lire une expression cron

```
0  6  *  *  *
│  │  │  │  └─ jour de la semaine  (0=dimanche, 1=lundi…)
│  │  │  └──── mois               (* = tous)
│  │  └─────── jour du mois       (* = tous)
│  └────────── heure              (6 = 6h00)
└───────────── minute             (0 = pile)
```

---

## Serveur temporaire vs serveur dédié

=== "Serveur temporaire (défaut)"

    ```bash
    python flows/scheduler.py
    ```

    Prefect crée un mini-serveur le temps du run, puis l'arrête.
    L'historique n'est **pas** conservé entre deux exécutions.
    Usage : **tests ponctuels**.

=== "Serveur dédié (recommandé)"

    ```bash
    # Terminal 1 — laisser tourner
    python -m prefect server start

    # Terminal 2 — lancer le pipeline
    python flows/scheduler.py
    ```

    Le serveur reste actif en permanence. L'historique est persisté.
    Le dashboard est accessible à tout moment sur **http://127.0.0.1:4200**.
    Usage : **production et présentation**.

---

## Commandes

```bash
# Lancer le pipeline une seule fois
python flows/scheduler.py

# Déployer avec planification quotidienne à 6h
python flows/scheduler.py --deploy --schedule daily-6am

# Déployer toutes les 30 minutes
python flows/scheduler.py --deploy --schedule every-30min

# Rapport de monitoring
python flows/scheduler.py --monitoring

# Historique des 10 derniers runs
python flows/scheduler.py --history 10

# Réinitialiser le journal
python flows/scheduler.py --reset

# Démarrer le dashboard Prefect
python -m prefect server start
```

---

## Dashboard Prefect

![Dashboard Prefect](images/Prefect.png)

Accessible sur **http://127.0.0.1:4200** après avoir lancé `python -m prefect server start`.

| Section | Contenu |
|---|---|
| **Tableau de bord** | Histogramme des runs — barres vertes = succès |
| **Parcours (Runs)** | Liste des exécutions avec durée et statut |
| **Écoulements** | Configuration du flow `school-analytics-pipeline` |
| **Déploiements** | Planification cron active |

!!! success "Résultats obtenus"
    - Plus de 89 runs exécutés
    - **98.13% de taux de réussite**
    - Planification active : toutes les 30 minutes (`every-30min`)
    - Monitoring automatique à chaque run
