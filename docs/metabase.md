<div class="page-header" markdown>
# Dashboard
Visualisation interactive des KPIs connectée aux tables analytiques PostgreSQL
</div>

> **Outil actuel :** Metabase (via Docker). Peut être remplacé par Power BI ou tout outil compatible PostgreSQL — seule la connexion aux tables `analytics_kpi*` est nécessaire.

---

![Dashboard](images/Métabase.png)

---

## Démarrage

```bash
docker-compose up -d
```

Puis ouvrir [http://localhost:3000](http://localhost:3000){ target="_blank" }

---

## Connexion à la base analytique

1. **Settings → Admin → Databases → Add database**
2. Remplir les champs :

| Champ | Valeur |
|---|---|
| Type | PostgreSQL |
| Nom | School Analytics |
| Host | `10.45.0.2` |
| Port | `30500` |
| Base de données | `webserver_prod_copy` |
| Utilisateur | `postgres` |
| Mot de passe | *(valeur du `.env`)* |

3. Cliquer **Save** puis **Sync database schema**

Les 8 tables `analytics_kpi*` apparaissent automatiquement dans le navigateur de données.

---

## Tables disponibles

| Table | Description |
|---|---|
| `analytics_kpi1_profils` | Profils par école et plateforme |
| `analytics_kpi1b_types_profils` | Répartition officiel / non officiel |
| `analytics_kpi2_messages` | Volume de publications par plateforme |
| `analytics_kpi3_top_plateformes` | Classement des plateformes par score |
| `analytics_kpi4_evolution` | Évolution quotidienne des publications |
| `analytics_kpi5_couverture` | Taux de couverture par plateforme |
| `analytics_kpi6_croissance` | Croissance mensuelle |
| `analytics_kpi7_classement_ecoles` | Score de présence digitale par école |

---

## Filtres disponibles

| Filtre | Type | Champ source |
|---|---|---|
| Plateforme | Catégorie | `plateforme` |
| Établissement | Catégorie | `school_name` / `nom_ecole` |
| Type d'établissement | Catégorie | `type_etablissement` |
| Date | Date | `date_collecte` |

---

## Résolution de problèmes

| Symptôme | Cause | Solution |
|---|---|---|
| Dashboard vide | Outil de visualisation non démarré | `docker-compose up -d` |
| Tables absentes | Pipeline non exécuté | `python scripts/main.py` |
| Données désynchronisées | Tables obsolètes | Relancer le pipeline |
| Erreur de connexion | Mauvais credentials | Vérifier le `.env` |
