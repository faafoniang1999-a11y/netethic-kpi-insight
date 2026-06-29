"""
tests/test_cleaner.py — Tests unitaires DataCleaner
Usage : python -m pytest tests/test_cleaner.py -v
"""

import pytest
import pandas as pd
from bson import ObjectId

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.transformers.cleaner import DataCleaner
from src.config import UNKNOWN_PLATFORM

cleaner = DataCleaner()


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def df_profiles_brut():
    return pd.DataFrame({
        "_id":          [ObjectId(), ObjectId(), ObjectId()],
        "url":          ["https://instagram.com/a", "https://facebook.com/b", "https://instagram.com/a"],
        "type":         ["officiel", "officiel", "officiel"],
        "school_id":    [[1], [2], [1]],
        "nb_followers": ["500", None, "300"],
    })

@pytest.fixture
def df_publications_brut():
    return pd.DataFrame({
        "profile_id":         [str(ObjectId()), str(ObjectId())],
        "likes":              ["10", "abc"],
        "number_of_comments": ["3", "5"],
        "url":                ["https://instagram.com/p/1", "https://facebook.com/p/2"],
        "created_at":         ["2024-01-15 10:00:00", "2024-03-20 08:00:00"],
    })

@pytest.fixture
def df_schools_brut():
    return pd.DataFrame({
        "school_id":   [1, 2, 2, 3],
        "school_name": ["Ecole A", "Ecole B", "Ecole B", None],
        "school_city": ["paris", "lyon", "lyon", "marseille"],
        "school_type": ["lycee", "0", None, "college"],
    })


# ============================================================
# extract_platform()
# ============================================================

def test_extract_platform_instagram():
    assert cleaner.extract_platform("https://www.instagram.com/ecole") == "Instagram"

def test_extract_platform_facebook():
    assert cleaner.extract_platform("https://www.facebook.com/ecole") == "Facebook"

def test_extract_platform_youtube():
    assert cleaner.extract_platform("https://www.youtube.com/channel/abc") == "YouTube"

def test_extract_platform_empty_returns_unknown():
    assert cleaner.extract_platform("") == UNKNOWN_PLATFORM

def test_extract_platform_none_returns_unknown():
    assert cleaner.extract_platform(None) == UNKNOWN_PLATFORM

def test_extract_platform_no_http_returns_tiktok():
    from src.config import TIKTOK_PLATFORM
    assert cleaner.extract_platform("naslachiente_2025") == TIKTOK_PLATFORM


# ============================================================
# clean_text()
# ============================================================

def test_clean_text_strips_spaces():
    assert cleaner.clean_text("  Bonjour  ") == "Bonjour"

def test_clean_text_removes_url():
    assert "https" not in cleaner.clean_text("Visitez https://example.com ici")

def test_clean_text_removes_mention():
    assert "@prof" not in cleaner.clean_text("Merci @prof pour tout")

def test_clean_text_removes_hashtag_symbol():
    assert "#" not in cleaner.clean_text("Super #ecole aujourd'hui")

def test_clean_text_none_returns_empty():
    assert cleaner.clean_text(None) == ""

def test_clean_text_non_string_returns_empty():
    assert cleaner.clean_text(123) == ""


# ============================================================
# to_int()
# ============================================================

def test_to_int_converts_strings():
    s = pd.Series(["10", "20", "abc", None])
    result = cleaner.to_int(s)
    assert result.dtype == int
    assert result[2] == 0
    assert result[3] == 0

def test_to_int_valid_values():
    s = pd.Series(["5", "100"])
    result = cleaner.to_int(s)
    assert result[0] == 5
    assert result[1] == 100


# ============================================================
# parse_dates()
# ============================================================

def test_parse_dates_creates_columns():
    df = pd.DataFrame({"created_at": ["2024-01-15", "2024-06-20"]})
    result = cleaner.parse_dates(df, "created_at")
    for col in ["mention_year", "mention_month", "mention_week", "mention_date"]:
        assert col in result.columns

def test_parse_dates_year_correct():
    df = pd.DataFrame({"created_at": ["2024-03-10"]})
    result = cleaner.parse_dates(df, "created_at")
    assert result["mention_year"].iloc[0] == 2024


# ============================================================
# clean_profiles()
# ============================================================

def test_clean_profiles_returns_dataframe(df_profiles_brut):
    df = cleaner.clean_profiles(df_profiles_brut)
    assert isinstance(df, pd.DataFrame)

def test_clean_profiles_removes_duplicates(df_profiles_brut):
    df = cleaner.clean_profiles(df_profiles_brut)
    assert df.duplicated().sum() == 0

def test_clean_profiles_has_plateforme(df_profiles_brut):
    df = cleaner.clean_profiles(df_profiles_brut)
    assert "plateforme" in df.columns

def test_clean_profiles_has_nb_abonnes(df_profiles_brut):
    df = cleaner.clean_profiles(df_profiles_brut)
    assert "nb_abonnes" in df.columns

def test_clean_profiles_raises_on_missing_column():
    with pytest.raises(Exception):
        cleaner.clean_profiles(pd.DataFrame({"col_inconnue": [1, 2]}))


# ============================================================
# clean_publications()
# ============================================================

def test_clean_publications_returns_dataframe(df_publications_brut):
    df = cleaner.clean_publications(df_publications_brut)
    assert isinstance(df, pd.DataFrame)

def test_clean_publications_nb_likes_is_int(df_publications_brut):
    df = cleaner.clean_publications(df_publications_brut)
    assert df["nb_likes"].dtype == int

def test_clean_publications_has_plateforme(df_publications_brut):
    df = cleaner.clean_publications(df_publications_brut)
    assert "plateforme" in df.columns

def test_clean_publications_has_jour_collecte(df_publications_brut):
    df = cleaner.clean_publications(df_publications_brut)
    assert "jour_collecte" in df.columns

def test_clean_publications_raises_on_missing_column():
    with pytest.raises(Exception):
        cleaner.clean_publications(pd.DataFrame({"col_inconnue": [1, 2]}))


# ============================================================
# clean_schools()
# ============================================================

def test_clean_schools_returns_dataframe(df_schools_brut):
    df = cleaner.clean_schools(df_schools_brut)
    assert isinstance(df, pd.DataFrame)

def test_clean_schools_removes_duplicates(df_schools_brut):
    df = cleaner.clean_schools(df_schools_brut)
    assert df["school_id"].duplicated().sum() == 0

def test_clean_schools_removes_null_names(df_schools_brut):
    df = cleaner.clean_schools(df_schools_brut)
    assert df["school_name"].isna().sum() == 0

def test_clean_schools_city_title_case(df_schools_brut):
    df = cleaner.clean_schools(df_schools_brut)
    assert "Paris" in df["school_city"].values

def test_clean_schools_type_fills_unknown(df_schools_brut):
    df = cleaner.clean_schools(df_schools_brut)
    assert "Non renseigné" in df["school_type"].values
    assert "0" not in df["school_type"].values

def test_clean_schools_raises_on_missing_column():
    with pytest.raises(Exception):
        cleaner.clean_schools(pd.DataFrame({"col_inconnue": [1, 2]}))
