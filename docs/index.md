<div class="hero" markdown>

# Netethic KPI Insight

Pipeline ETL d'analyse de la visibilité des établissements scolaires
sur les réseaux sociaux et le web

*Développé par **Axone Data** — Avril 2026*

[Voir le dashboard](dashboard.md){ .md-button .md-button--primary }
[Pipeline ETL](pipeline_etl.md){ .md-button }

</div>

<div class="stats-row">
  <div class="stat-card">
    <span class="stat-value">24</span>
    <span class="stat-label">Établissements</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">51 802</span>
    <span class="stat-label">Publications</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">3 484</span>
    <span class="stat-label">Profils collectés</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">9</span>
    <span class="stat-label">Plateformes</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">8</span>
    <span class="stat-label">Tables analytics</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">98.1%</span>
    <span class="stat-label">Taux de succès</span>
  </div>
</div>

## Contexte

L'entreprise collecte des données brutes provenant des réseaux sociaux et du web, stockées dans **MongoDB**, ainsi que des données internes sur les écoles dans **PostgreSQL**. Ces données ne sont pas exploitées pour produire des analyses ou des indicateurs.

Ce projet met en place un pipeline ETL complet pour transformer ces données brutes en KPIs exploitables, visualisables dans un **Dashboard** et orchestrés automatiquement avec **Prefect**.

---

## Exploration rapide

<div class="quick-nav">
  <a href="dashboard/" class="nav-card">Visualisations KPI</a>
  <a href="rapport_insights/" class="nav-card">Analyse</a>
  <a href="pipeline_etl/" class="nav-card">Pipeline ETL</a>
  <a href="architecture/" class="nav-card">Architecture</a>
  <a href="scheduler/" class="nav-card">Orchestration</a>
  <a href="metabase/" class="nav-card">Dashboard</a>
</div>
