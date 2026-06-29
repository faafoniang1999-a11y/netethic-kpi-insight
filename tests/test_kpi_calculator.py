"""
tests/test_kpi_calculator.py — Tests unitaires KPICalculator
Usage : python -m pytest tests/test_kpi_calculator.py -v
"""

import pytest
import pandas as pd
import numpy as np

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.analytics.kpi_calculator import KPICalculator

calc = KPICalculator()


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def df_schools():
    return pd.DataFrame({
        "school_id":   [1, 2, 3],
        "school_name": ["Ecole A", "Ecole B", "Ecole C"],
        "school_city": ["Paris", "Lyon", "Marseille"],
        "school_type": ["lycee", "college", "primaire"],
    })

@pytest.fixture
def df_profiles():
    return pd.DataFrame({
        "profile_id": ["p1", "p2", "p3", "p4"],
        "school_id":  [1, 2, 1, 3],
        "type":       ["officiel", "officiel", "non-officiel", "officiel"],
        "nb_abonnes": [500, 300, 200, 100],
        "plateforme": ["Instagram", "Facebook", "Instagram", "Twitter/X"],
    })

@pytest.fixture
def df_pubs_enriched():
    return pd.DataFrame({
        "profile_id":      ["p1", "p2", "p3", "p4"],
        "school_id":       [1.0, 2.0, 1.0, 3.0],
        "school_name":     ["Ecole A", "Ecole B", "Ecole A", "Ecole C"],
        "plateforme":      ["Instagram", "Facebook", "Instagram", "Twitter/X"],
        "nb_likes":        [100, 50, 80, 20],
        "nb_commentaires": [10, 5, 8, 2],
        "jour_collecte":   pd.to_datetime(["2024-01-01", "2024-01-02", "2024-02-01", "2024-02-15"]),
        "mois_collecte":   pd.period_range("2024-01", periods=4, freq="M"),
    })


# ============================================================
# normalize()
# ============================================================

def test_normalize_range():
    s = pd.Series([0, 5, 10])
    result = calc.normalize(s)
    assert result.min() >= 0
    assert result.max() <= 1

def test_normalize_uniform_returns_half():
    s = pd.Series([5, 5, 5])
    result = calc.normalize(s)
    assert (result == 0.5).all()


# ============================================================
# KPI 1 — compute_kpi1_profils()
# ============================================================

def test_kpi1_returns_dataframe(df_profiles, df_schools):
    result = calc.compute_kpi1_profils(df_profiles, df_schools)
    assert isinstance(result, pd.DataFrame)

def test_kpi1_has_nb_profils(df_profiles, df_schools):
    result = calc.compute_kpi1_profils(df_profiles, df_schools)
    assert "nb_profils" in result.columns

def test_kpi1_raises_on_missing_column(df_schools):
    with pytest.raises(Exception):
        calc.compute_kpi1_profils(pd.DataFrame({"col": [1]}), df_schools)


# ============================================================
# KPI 1b — compute_kpi1b_types()
# ============================================================

def test_kpi1b_returns_dataframe(df_profiles):
    result = calc.compute_kpi1b_types(df_profiles)
    assert isinstance(result, pd.DataFrame)

def test_kpi1b_has_pct(df_profiles):
    result = calc.compute_kpi1b_types(df_profiles)
    assert "pct" in result.columns

def test_kpi1b_pct_sums_100(df_profiles):
    result = calc.compute_kpi1b_types(df_profiles)
    assert abs(result["pct"].sum() - 100.0) < 0.1

def test_kpi1b_raises_on_missing_column():
    with pytest.raises(Exception):
        calc.compute_kpi1b_types(pd.DataFrame({"col": [1]}))


# ============================================================
# KPI 2 — compute_kpi2_messages()
# ============================================================

def test_kpi2_returns_dataframe(df_pubs_enriched):
    result = calc.compute_kpi2_messages(df_pubs_enriched)
    assert isinstance(result, pd.DataFrame)

def test_kpi2_has_required_columns(df_pubs_enriched):
    result = calc.compute_kpi2_messages(df_pubs_enriched)
    for col in ["plateforme", "nb_messages", "total_likes", "total_comments"]:
        assert col in result.columns

def test_kpi2_raises_on_missing_column():
    with pytest.raises(Exception):
        calc.compute_kpi2_messages(pd.DataFrame({"col": [1]}))


# ============================================================
# KPI 3 — compute_kpi3_top_plateformes()
# ============================================================

def test_kpi3_returns_dataframe(df_pubs_enriched):
    kpi2 = calc.compute_kpi2_messages(df_pubs_enriched)
    result = calc.compute_kpi3_top_plateformes(kpi2)
    assert isinstance(result, pd.DataFrame)

def test_kpi3_has_score(df_pubs_enriched):
    kpi2 = calc.compute_kpi2_messages(df_pubs_enriched)
    result = calc.compute_kpi3_top_plateformes(kpi2)
    assert "score" in result.columns

def test_kpi3_top_n_respected(df_pubs_enriched):
    kpi2 = calc.compute_kpi2_messages(df_pubs_enriched)
    result = calc.compute_kpi3_top_plateformes(kpi2, top_n=2)
    assert len(result) <= 2


# ============================================================
# KPI 4 — compute_kpi4_evolution()
# ============================================================

def test_kpi4_returns_dataframe(df_pubs_enriched):
    result = calc.compute_kpi4_evolution(df_pubs_enriched)
    assert isinstance(result, pd.DataFrame)

def test_kpi4_has_required_columns(df_pubs_enriched):
    result = calc.compute_kpi4_evolution(df_pubs_enriched)
    for col in ["date_collecte", "plateforme", "nb_messages"]:
        assert col in result.columns

def test_kpi4_raises_on_missing_column():
    with pytest.raises(Exception):
        calc.compute_kpi4_evolution(pd.DataFrame({"col": [1]}))


# ============================================================
# KPI 5 — compute_kpi5_couverture()
# ============================================================

def test_kpi5_returns_dataframe(df_profiles):
    result = calc.compute_kpi5_couverture(df_profiles, total_schools=3)
    assert isinstance(result, pd.DataFrame)

def test_kpi5_has_taux_couverture(df_profiles):
    result = calc.compute_kpi5_couverture(df_profiles, total_schools=3)
    assert "taux_couverture_pct" in result.columns

def test_kpi5_raises_on_zero_schools(df_profiles):
    with pytest.raises(ValueError):
        calc.compute_kpi5_couverture(df_profiles, total_schools=0)


# ============================================================
# KPI 6 — compute_kpi6_croissance()
# ============================================================

def test_kpi6_returns_dataframe(df_pubs_enriched):
    result = calc.compute_kpi6_croissance(df_pubs_enriched)
    assert isinstance(result, pd.DataFrame)

def test_kpi6_has_taux_croissance(df_pubs_enriched):
    result = calc.compute_kpi6_croissance(df_pubs_enriched)
    assert "taux_croissance_pct" in result.columns

def test_kpi6_raises_on_missing_column():
    with pytest.raises(Exception):
        calc.compute_kpi6_croissance(pd.DataFrame({"col": [1]}))


# ============================================================
# KPI 7 — compute_kpi7_classement()
# ============================================================

def test_kpi7_returns_dataframe(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_kpi7_classement(df_schools, df_profiles, df_pubs_enriched)
    assert isinstance(result, pd.DataFrame)

def test_kpi7_has_score_presence(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_kpi7_classement(df_schools, df_profiles, df_pubs_enriched)
    assert "score_presence" in result.columns

def test_kpi7_score_between_0_and_1(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_kpi7_classement(df_schools, df_profiles, df_pubs_enriched)
    assert (result["score_presence"] >= 0).all()
    assert (result["score_presence"] <= 1).all()

def test_kpi7_sorted_descending(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_kpi7_classement(df_schools, df_profiles, df_pubs_enriched)
    scores = result["score_presence"].tolist()
    assert scores == sorted(scores, reverse=True)


# ============================================================
# compute_all()
# ============================================================

def test_compute_all_returns_dict(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_all(df_schools, df_profiles, df_pubs_enriched)
    assert isinstance(result, dict)

def test_compute_all_has_all_kpis(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_all(df_schools, df_profiles, df_pubs_enriched)
    expected_keys = [
        "analytics_kpi1_profils",
        "analytics_kpi1b_types_profils",
        "analytics_kpi2_messages",
        "analytics_kpi3_top_plateformes",
        "analytics_kpi4_evolution",
        "analytics_kpi5_couverture",
        "analytics_kpi6_croissance",
        "analytics_kpi7_classement_ecoles",
    ]
    for key in expected_keys:
        assert key in result

def test_compute_all_values_are_dataframes(df_schools, df_profiles, df_pubs_enriched):
    result = calc.compute_all(df_schools, df_profiles, df_pubs_enriched)
    for name, df in result.items():
        assert isinstance(df, pd.DataFrame), f"{name} n'est pas un DataFrame"
