<div class="page-header" markdown>
# Dictionnaire de données
Structure des 8 tables analytiques dans PostgreSQL — schéma `public`, base `webserver_prod_copy`
</div>

!!! note "Cycle de vie des tables"
    Toutes les tables sont recréées à chaque exécution du pipeline (`if_exists='replace'`).

---

## analytics_kpi1_profils

Nombre de comptes réseaux sociaux par école et par plateforme.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `school_name` | text | Nom de l'école | `Lycée Victor Hugo` |
| `school_city` | text | Ville | `Paris` |
| `plateforme` | text | Réseau social | `Instagram` |
| `nb_profils` | integer | Nombre de comptes actifs | `3` |

**Clé :** `school_name` + `plateforme` · **~84 lignes**

---

## analytics_kpi1b_types_profils

Répartition des comptes entre officiels et non officiels.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `type_profil` | text | Type de compte | `officiel` |
| `nb_profils` | integer | Nombre de comptes | `142` |
| `pct` | float | Part en % | `85.5` |

**2 lignes** (officiel / non officiel)

---

## analytics_kpi2_messages

Volume total de publications et engagement par plateforme.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `plateforme` | text | Réseau social | `Facebook` |
| `nb_messages` | integer | Publications | `12 450` |
| `total_likes` | integer | Total des likes | `85 200` |
| `total_comments` | integer | Total des commentaires | `3 100` |

**Clé :** `plateforme` · **~9 lignes**

---

## analytics_kpi3_top_plateformes

Classement des plateformes par score composite (volume + engagement).

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `rang` | integer | Position | `1` |
| `plateforme` | text | Réseau social | `Instagram` |
| `nb_messages` | integer | Publications | `18 200` |
| `total_likes` | integer | Likes | `120 000` |
| `total_comments` | integer | Commentaires | `4 500` |
| `engagement` | integer | Likes + commentaires | `124 500` |
| `eng_par_msg` | float | Engagement moyen/publication | `6.8` |
| `score` | float | Score normalisé (0 à 1) | `0.872` |

**Clé :** `rang` · **~9 lignes**

---

## analytics_kpi4_evolution

Évolution quotidienne des publications par école et par plateforme.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `date_collecte` | date | Date de la publication | `2024-03-15` |
| `plateforme` | text | Réseau social | `Twitter/X` |
| `nom_ecole` | text | Nom de l'école | `Collège Jean Moulin` |
| `nb_messages` | integer | Publications ce jour | `5` |

**Clé :** `date_collecte` + `plateforme` + `nom_ecole` · **~1 787 lignes**

---

## analytics_kpi5_couverture

Pourcentage d'écoles présentes sur chaque plateforme.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `plateforme` | text | Réseau social | `Facebook` |
| `nb_ecoles_presentes` | integer | Écoles avec un compte | `18` |
| `taux_couverture_pct` | float | % d'écoles présentes | `75.0` |

**Clé :** `plateforme` · **~8 lignes**

---

## analytics_kpi6_croissance

Taux de croissance mensuel des publications.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `mois` | text | Mois (YYYY-MM) | `2024-03` |
| `nb_messages` | integer | Publications ce mois | `2 340` |
| `taux_croissance_pct` | float | Variation vs mois précédent (%) | `12.5` |

**Clé :** `mois` · **~22 lignes** · `taux_croissance_pct` est NULL pour le premier mois

---

## analytics_kpi7_classement_ecoles

Score composite de présence digitale par école.

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `school_id` | integer | Identifiant unique | `42` |
| `nom_ecole` | text | Nom de l'école | `Lycée Marie Curie` |
| `ville` | text | Ville | `Versailles` |
| `type_etablissement` | text | Type d'école | `lycee` |
| `nb_profils` | integer | Comptes actifs | `5` |
| `nb_plateformes` | integer | Réseaux utilisés | `3` |
| `nb_abonnes` | integer | Total abonnés | `8 500` |
| `nb_publications` | integer | Total publications | `1 200` |
| `total_likes` | integer | Total likes | `45 000` |
| `total_comments` | integer | Total commentaires | `1 800` |
| `score_presence` | float | Score (0 à 1) | `0.754` |

**Clé :** `nom_ecole` · **Tri :** `score_presence` décroissant · **24 lignes**

---

## Calcul du score de présence (KPI 7)

```
score = 0.25 × norm(nb_profils)
      + 0.20 × norm(nb_plateformes)
      + 0.20 × norm(nb_abonnes)
      + 0.20 × norm(nb_publications)
      + 0.15 × norm(total_likes)
```

`norm(x) = (x − min) / (max − min)` — normalisation min-max entre 0 et 1.
