"""
tests/test_mapper.py — Tests unitaires SchoolMapper
Usage : python -m pytest tests/test_mapper.py -v
"""

import pytest
import pandas as pd

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.transformers.mapper import SchoolMapper

mapper = SchoolMapper()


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
        "school_id":  [1, 2, 99, 1],
        "type":       ["officiel", "officiel", "officiel", "non-officiel"],
        "nb_abonnes": [500, 300, 100, 200],
        "plateforme": ["Instagram", "Facebook", "Twitter/X", "Instagram"],
    })

@pytest.fixture
def df_publications():
    return pd.DataFrame({
        "profile_id":      ["p1", "p2", "p3"],
        "nb_likes":        [10, 5, 8],
        "nb_commentaires": [2, 1, 3],
        "plateforme":      ["Instagram", "Facebook", "Instagram"],
        "jour_collecte":   pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]),
        "mois_collecte":   pd.period_range("2024-01", periods=3, freq="M"),
    })


# ============================================================
# filter_profiles_by_schools()
# ============================================================

def test_filter_profiles_keeps_valid(df_profiles, df_schools):
    result = mapper.filter_profiles_by_schools(df_profiles, df_schools)
    assert set(result["school_id"].unique()).issubset({1, 2, 3})

def test_filter_profiles_removes_unknown(df_profiles, df_schools):
    result = mapper.filter_profiles_by_schools(df_profiles, df_schools)
    assert 99 not in result["school_id"].values

def test_filter_profiles_returns_dataframe(df_profiles, df_schools):
    result = mapper.filter_profiles_by_schools(df_profiles, df_schools)
    assert isinstance(result, pd.DataFrame)

def test_filter_profiles_raises_on_missing_column(df_schools):
    df_bad = pd.DataFrame({"col_inconnue": [1, 2]})
    with pytest.raises(Exception):
        mapper.filter_profiles_by_schools(df_bad, df_schools)


# ============================================================
# join_profiles_schools()
# ============================================================

def test_join_profiles_schools_returns_dataframe(df_profiles, df_schools):
    result = mapper.join_profiles_schools(df_profiles, df_schools)
    assert isinstance(result, pd.DataFrame)

def test_join_profiles_schools_adds_school_name(df_profiles, df_schools):
    result = mapper.join_profiles_schools(df_profiles, df_schools)
    assert "school_name" in result.columns

def test_join_profiles_schools_adds_school_city(df_profiles, df_schools):
    result = mapper.join_profiles_schools(df_profiles, df_schools)
    assert "school_city" in result.columns

def test_join_profiles_schools_raises_on_missing_column(df_profiles):
    df_bad = pd.DataFrame({"col_inconnue": [1, 2]})
    with pytest.raises(Exception):
        mapper.join_profiles_schools(df_profiles, df_bad)


# ============================================================
# join_publications_profiles()
# ============================================================

def test_join_publications_profiles_returns_dataframe(df_publications, df_profiles):
    result = mapper.join_publications_profiles(df_publications, df_profiles)
    assert isinstance(result, pd.DataFrame)

def test_join_publications_profiles_adds_school_id(df_publications, df_profiles):
    result = mapper.join_publications_profiles(df_publications, df_profiles)
    assert "school_id" in result.columns

def test_join_publications_profiles_raises_on_missing_column(df_publications):
    df_bad = pd.DataFrame({"col_inconnue": [1, 2]})
    with pytest.raises(Exception):
        mapper.join_publications_profiles(df_publications, df_bad)


# ============================================================
# join_publications_schools()
# ============================================================

def test_join_publications_schools_returns_dataframe(df_publications, df_schools):
    df_pubs = df_publications.copy()
    df_pubs["school_id"] = [1, 2, 1]
    result = mapper.join_publications_schools(df_pubs, df_schools)
    assert isinstance(result, pd.DataFrame)

def test_join_publications_schools_adds_school_name(df_publications, df_schools):
    df_pubs = df_publications.copy()
    df_pubs["school_id"] = [1, 2, 1]
    result = mapper.join_publications_schools(df_pubs, df_schools)
    assert "school_name" in result.columns


# ============================================================
# build_enriched_publications()
# ============================================================

def test_build_enriched_returns_dataframe(df_publications, df_profiles, df_schools):
    result = mapper.build_enriched_publications(df_publications, df_profiles, df_schools)
    assert isinstance(result, pd.DataFrame)

def test_build_enriched_has_school_name(df_publications, df_profiles, df_schools):
    result = mapper.build_enriched_publications(df_publications, df_profiles, df_schools)
    assert "school_name" in result.columns

def test_build_enriched_no_null_school_id(df_publications, df_profiles, df_schools):
    result = mapper.build_enriched_publications(df_publications, df_profiles, df_schools)
    assert result["school_id"].isna().sum() == 0

def test_build_enriched_raises_on_missing_column(df_schools):
    df_bad = pd.DataFrame({"col_inconnue": [1, 2]})
    with pytest.raises(Exception):
        mapper.build_enriched_publications(df_bad, df_bad, df_schools)
