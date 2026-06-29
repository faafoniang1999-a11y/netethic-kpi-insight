<div class="page-header" markdown>
# Dashboard KPI
Visualisations des 8 indicateurs — présence, engagement, évolution et classement
</div>

<div class="stats-row">
  <div class="stat-card">
    <span class="stat-value">3 484</span>
    <span class="stat-label">Profils collectés</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">51 802</span>
    <span class="stat-label">Publications</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">24</span>
    <span class="stat-label">Établissements</span>
  </div>
  <div class="stat-card">
    <span class="stat-value">9</span>
    <span class="stat-label">Plateformes</span>
  </div>
</div>

---

## Présence sur les réseaux sociaux

<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin: 1.5rem 0;">
  <div>
    <p style="font-weight:700; color:#0d1b2a; margin-bottom:10px;">Volume de publications par plateforme</p>
    <img src="../assets/kpi2_messages.png" alt="KPI 2 - Volume par plateforme" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10);">
  </div>
  <div>
    <p style="font-weight:700; color:#0d1b2a; margin-bottom:10px;">Types de profils (officiel / individuel)</p>
    <img src="../assets/kpi1b_types.png" alt="KPI 1b - Types de profils" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10);">
  </div>
</div>

---

## Top plateformes — Score composite

<img src="../assets/kpi3_top_plateformes.png" alt="KPI 3 - Top plateformes" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10); margin-bottom:2rem;">

!!! tip "Instagram en tête"
    Instagram obtient le **score composite le plus élevé (0.93 / 1)** grâce à un engagement de 566 likes par publication — 6× plus que Facebook.

---

## Profils actifs par école

<img src="../assets/kpi1_profils.png" alt="KPI 1 - Profils par école" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10); margin-bottom:2rem;">

---

## Taux de couverture par plateforme

<img src="../assets/kpi5_couverture.png" alt="KPI 5 - Taux de couverture" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10); margin-bottom:2rem;">

---

## Classement des écoles

<img src="../assets/kpi7_classement.png" alt="KPI 7 - Classement des écoles" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10); margin-bottom:2rem;">

---

## Tendances temporelles

<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin: 1.5rem 0;">
  <div>
    <p style="font-weight:700; color:#0d1b2a; margin-bottom:10px;">Évolution hebdomadaire (top 5 plateformes)</p>
    <img src="../assets/kpi4_evolution.png" alt="KPI 4 - Evolution" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10);">
  </div>
  <div>
    <p style="font-weight:700; color:#0d1b2a; margin-bottom:10px;">Croissance mensuelle des publications</p>
    <img src="../assets/kpi6_croissance.png" alt="KPI 6 - Croissance" style="width:100%; border-radius:10px; box-shadow:0 4px 16px rgba(0,0,0,0.10);">
  </div>
</div>

---

!!! info "Dashboard Metabase interactif"
    Pour des visualisations interactives avec filtres dynamiques (plateforme, établissement, date), ouvrez le dashboard Metabase :
    ```bash
    docker-compose up -d
    ```
    Puis rendez-vous sur [http://localhost:3000](http://localhost:3000){ target="_blank" }
