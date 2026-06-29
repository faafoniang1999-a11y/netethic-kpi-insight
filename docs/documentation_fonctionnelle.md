# School Visibility Analytics

Système d'analyse exploratoire de la visibilité des établissements scolaires sur les réseaux sociaux et le web.

| | |
|---|---|
| **Auteur** | Axone Data |
| **Version** | 1.0 |
| **Date** | 16/04/2026 |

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

## Problème résolu

**Avant ce projet :**

- Les données étaient collectées mais jamais analysées
- Impossible de savoir quelles écoles sont les plus visibles en ligne
- Impossible de comparer les plateformes entre elles
- Aucun indicateur de suivi dans le temps

**Après ce projet :**

- 8 indicateurs calculés automatiquement
- Un tableau de bord interactif mis à jour à chaque exécution
- Classement des écoles par score de présence digitale
- Suivi de l'évolution mensuelle des publications

---

## Sources de données

| Source | Technologie | Contenu | Volume |
|---|---|---|---|
| Source 1 | PostgreSQL | Référentiel des établissements scolaires | 24 écoles |
| Source 2 | MongoDB | Comptes réseaux sociaux et publications collectées | ~58 000 documents |

---

## Fonctionnement général

Le système fonctionne en 3 grandes étapes automatisées :

**Étape 1 — Extraction**
Le système se connecte aux deux bases de données et récupère toutes les données : les comptes des écoles, les publications collectées et le référentiel des établissements.

**Étape 2 — Transformation**
Les données brutes sont nettoyées et normalisées : suppression des doublons, correction des valeurs incorrectes, détection automatique de la plateforme depuis les URLs. Les données des différentes sources sont ensuite reliées pour savoir quelle publication appartient à quelle école.

**Étape 3 — Chargement**
Les indicateurs calculés sont enregistrés dans la base de données et exportés en fichiers CSV. Le tableau de bord se met à jour automatiquement.

---

## Les 8 indicateurs produits

| Indicateur | Ce qu'il mesure |
|---|---|
| KPI 1 — Profils par école | Nombre de comptes actifs par école et par plateforme |
| KPI 1b — Types de profils | Répartition entre comptes officiels et non officiels |
| KPI 2 — Volume de publications | Nombre total de posts et engagement par plateforme |
| KPI 3 — Top plateformes | Classement des réseaux sociaux par score composite |
| KPI 4 — Évolution quotidienne | Nombre de publications par jour et par école |
| KPI 5 — Taux de couverture | Pourcentage d'écoles présentes sur chaque plateforme |
| KPI 6 — Croissance mensuelle | Évolution du volume de publications mois par mois |
| KPI 7 — Classement des écoles | Score global de présence digitale par établissement |

**Score de présence digitale (KPI 7) — 5 critères pondérés :**

| Critère | Poids |
|---|---|
| Nombre de comptes actifs | 25% |
| Nombre de plateformes utilisées | 20% |
| Nombre d'abonnés | 20% |
| Nombre de publications | 20% |
| Nombre de likes | 15% |

---

## Tableau de bord

Le tableau de bord est accessible depuis un navigateur web. Il affiche tous les indicateurs sous forme de graphiques interactifs.

**Chiffres clés :**

| Indicateur | Valeur |
|---|---|
| Établissements analysés | 24 |
| Comptes réseaux sociaux | 3 484 |
| Publications collectées | 51 802 |
| Plateformes couvertes | 9 |

**Graphiques disponibles :**

- Nombre de profils par établissement et par plateforme
- Répartition des types de profils
- Taux de couverture par plateforme
- Top 5 des plateformes par score
- Classement des écoles par score de présence
- Évolution quotidienne des publications
- Croissance mensuelle des publications

**Filtres disponibles :**
Plateforme, établissement, type d'école, période.

**Top 5 des écoles les mieux classées :**

| Rang | École | Ville | Score |
|---|---|---|---|
| 1 | LEON L'AFRICAIN BOURGOGNE | Casablanca | 0,60 |
| 2 | Campus des métiers SCSE | Orléans | 0,58 |
| 3 | Initial School | Paris | 0,38 |
| 4 | Collège Saint-Louis La Roche Sur Yon | La Roche-sur-Yon | 0,36 |
| 5 | Collège Regnault | Tanger | 0,33 |

---

## Technologies utilisées

| Technologie | Rôle |
|---|---|
| Python | Développement du pipeline |
| MongoDB | Base de données des réseaux sociaux |
| PostgreSQL | Base de données des écoles et analytics |
| Metabase | Tableau de bord interactif |
| Docker | Déploiement de Metabase |
| GitLab CI/CD | Tests automatiques à chaque modification |

---

## Livrables

- Un pipeline de données automatisé lancé en une seule commande
- 8 tables analytics dans PostgreSQL mises à jour automatiquement
- 8 fichiers CSV exportés à chaque exécution
- Un tableau de bord interactif avec 11 graphiques
- Une documentation technique complète
- 155 tests automatisés garantissant la fiabilité du système

---

*Documentation Fonctionnelle v1.0 — Axone Data — 16/04/2026*
