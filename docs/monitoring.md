<div class="page-header" markdown>
# Monitoring & Gestion des échecs
Journal des runs, hooks Prefect et escalade d'alertes — `flows/monitoring.py`
</div>

**Fichier :** `flows/monitoring.py`
**Journal :** `logs/run_history.json`

Le module de monitoring enregistre et analyse l'historique de toutes les exécutions du pipeline. Il fonctionne en liaison directe avec Prefect via des **hooks**.

---

## Journal des runs

À chaque exécution, une entrée est ajoutée dans `logs/run_history.json` :

```json
{
  "timestamp":  "2026-04-21T10:22:06",
  "status":     "success",
  "duration_s": 8.4,
  "details":    { "flow_run_id": "abc123" }
}
```

| Champ | Description |
|---|---|
| `timestamp` | Date et heure de fin du run |
| `status` | `success`, `failure` ou `cancelled` |
| `duration_s` | Durée d'exécution en secondes |
| `details` | Informations complémentaires (ID Prefect, erreur…) |

!!! info "Capacité du journal"
    Le journal conserve les **100 dernières entrées** au maximum.

---

## Hooks Prefect

Les hooks sont des fonctions appelées **automatiquement** par Prefect lorsque le pipeline change d'état :

```python
@flow(
    on_completion=[on_flow_completion],
    on_failure=[on_flow_failure],
    on_cancellation=[on_flow_cancellation],
)
```

| Hook | Déclenchement | Action |
|---|---|---|
| `on_flow_completion` | À chaque succès | Enregistre `"success"` dans le journal |
| `on_flow_failure` | À chaque échec | Enregistre `"failure"` + alerte console |
| `on_flow_cancellation` | Si le run est annulé | Enregistre `"cancelled"` |

---

## Commandes de suivi

```bash
# Rapport global
python flows/scheduler.py --monitoring

# Rapport sur les 20 derniers runs
python flows/scheduler.py --last 20

# Historique des 10 derniers runs
python flows/scheduler.py --history 10

# Réinitialiser le journal
python flows/scheduler.py --reset
```

Exemple de sortie :

```
==================================================
  RAPPORT DE SUIVI — School Analytics
==================================================
  Runs total        : 89
  Succès            : 87
  Échecs            : 2
  Taux de succès    : 97.8%
  Durée moyenne     : 28s
  Dernier run       : 2026-04-21T10:22:06
  Statut dernier    : SUCCESS
==================================================
```

---

## Gestion des échecs — 3 niveaux

### Niveau 1 — Retry automatique

Si une task échoue, Prefect réessaye automatiquement avant de déclarer l'échec définitif.

| Task | Retries | Délai |
|---|---|---|
| Connexion aux sources | 3 | 30 secondes |
| Extraction des données | 2 | 60 secondes |
| Chargement PostgreSQL | 2 | 30 secondes |

### Niveau 2 — Fallback CSV automatique

Si PostgreSQL est toujours indisponible après tous les retries, le pipeline **ne s'arrête pas**. Il sauvegarde les KPIs dans `output/csv_fallback/<horodatage>/` :

```python
try:
    load_postgres(kpis, pg)
except Exception:
    fallback(kpis)   # export CSV de secours
```

!!! warning "Action manuelle requise"
    Les CSV de secours devront être chargés manuellement en base une fois PostgreSQL rétabli.

### Niveau 3 — Escalade d'alerte

Si **3 échecs consécutifs** sont détectés, une alerte s'affiche dans les logs :

```
============================================================
  ESCALATION: 3 consecutive failures detected!
  Check PostgreSQL and MongoDB connections.
  Logs: logs/run_history.json
============================================================
```

Le seuil est configurable dans `flows/scheduler.py` :

```python
MAX_CONSECUTIVE_FAILURES = 3
```
