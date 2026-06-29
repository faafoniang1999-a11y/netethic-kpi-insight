"""
test_transform.py — Tests unitaires du module transform.py
Usage : pytest tests/test_transform.py -v
"""

import pytest
import sys
import os
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from transform import (
    detect_platform, clean_text, detect_school,
    clean_schools, clean_profiles, clean_posts,
    enrich_posts, normalize
)


# ============================================================
# TEST DETECT_PLATFORM
# ============================================================

def test_detect_platform_instagram():
    assert detect_platform('https://www.instagram.com/ecole_test') == 'Instagram'

def test_detect_platform_facebook():
    assert detect_platform('https://www.facebook.com/ecole') == 'Facebook'

def test_detect_platform_twitter():
    assert detect_platform('https://twitter.com/ecole') == 'Twitter/X'

def test_detect_platform_x():
    assert detect_platform('https://x.com/ecole') == 'Twitter/X'

def test_detect_platform_youtube():
    assert detect_platform('https://www.youtube.com/channel/abc') == 'YouTube'

def test_detect_platform_tiktok():
    assert detect_platform('https://www.tiktok.com/@ecole') == 'TikTok'

def test_detect_platform_threads():
    assert detect_platform('https://www.threads.com/@ecole') == 'Threads'

def test_detect_platform_no_http():
    assert detect_platform('naslachiente_2025-03-21') == 'TikTok/Instagram (non resolu)'

def test_detect_platform_empty():
    assert detect_platform('') == 'Inconnu'

def test_detect_platform_none():
    assert detect_platform(None) == 'Inconnu'

def test_detect_platform_unknown():
    assert detect_platform('https://www.autresite.com') == 'Autre'


# ============================================================
# TEST CLEAN_TEXT
# ============================================================

def test_clean_text_strips_spaces():
    assert clean_text('  Bonjour  ') == 'Bonjour'

def test_clean_text_empty_returns_none():
    assert clean_text('') is None

def test_clean_text_spaces_only_returns_none():
    assert clean_text('   ') is None

def test_clean_text_none_returns_none():
    assert clean_text(None) is None

def test_clean_text_normal():
    assert clean_text('Leon Africain') == 'Leon Africain'


# ============================================================
# TEST NORMALIZE
# ============================================================

def test_normalize_range():
    s = pd.Series([0, 5, 10])
    result = normalize(s)
    assert result.min() >= 0
    assert result.max() <= 1

def test_normalize_max_is_one():
    s = pd.Series([1, 2, 3, 4, 5])
    result = normalize(s)
    assert abs(result.max() - 1.0) < 0.01

def test_normalize_min_is_zero():
    s = pd.Series([1, 2, 3, 4, 5])
    result = normalize(s)
    assert abs(result.min() - 0.0) < 0.01


# ============================================================
# TEST CLEAN_SCHOOLS
# ============================================================

@pytest.fixture
def df_ecoles_brut():
    return pd.DataFrame({
        'school_id':          [1, 2, 2, 3, 4],
        'nom_ecole':          ['Ecole A', 'Ecole B', 'Ecole B', None, '  Ecole D  '],
        'nom_ecole_fr':       ['Ecole A', 'Ecole B', 'Ecole B', None, 'Ecole D'],
        'ville':              ['paris', 'lyon', 'lyon', 'marseille', 'bordeaux'],
        'type_etablissement': ['lycee', 'college', 'college', 'primaire', 'lycee'],
        'email_contact':      ['a@test.com', None, None, 'c@test.com', 'd@test.com'],
        'site_web':           [None, 'www.b.fr', 'www.b.fr', None, None],
        'adresse':            [None, None, None, None, None],
        'code_postal':        [75001, 69001, 69001, 13001, 33001],
        'telephone':          [None, None, None, None, None],
        'latitude':           [48.8, 45.7, 45.7, 43.3, 44.8],
        'longitude':          [2.3, 4.8, 4.8, 5.4, -0.6],
        'collecte_active':    [True, False, False, None, True],
        'score_toxicite':     [0.1, 0.2, 0.2, 0.3, 0.0],
    })

def test_clean_schools_removes_duplicates(df_ecoles_brut):
    df = clean_schools(df_ecoles_brut)
    assert df['school_id'].duplicated().sum() == 0

def test_clean_schools_removes_null_names(df_ecoles_brut):
    df = clean_schools(df_ecoles_brut)
    assert df['nom_ecole'].isna().sum() == 0

def test_clean_schools_strips_names(df_ecoles_brut):
    df = clean_schools(df_ecoles_brut)
    assert 'Ecole D' in df['nom_ecole'].values

def test_clean_schools_ville_title_case(df_ecoles_brut):
    df = clean_schools(df_ecoles_brut)
    assert 'Paris' in df['ville'].values

def test_clean_schools_school_id_is_int(df_ecoles_brut):
    df = clean_schools(df_ecoles_brut)
    assert df['school_id'].dtype == int


# ============================================================
# TEST CLEAN_POSTS
# ============================================================

@pytest.fixture
def pubs_docs_sample():
    from bson import ObjectId
    return [
        {
            '_id': ObjectId(), 'profile_id': ObjectId(),
            'url': 'https://www.instagram.com/post/1',
            'likes': '10', 'number_of_comments': '5',
            'date': '2024-06-01', 'created_at': '2024-06-01 10:00:00',
            'author': 'user1', 'text': 'Super ecole !'
        },
        {
            '_id': ObjectId(), 'profile_id': ObjectId(),
            'url': 'https://www.facebook.com/post/2',
            'likes': '-1', 'number_of_comments': '3',
            'date': '2024-06-02', 'created_at': '2024-06-02 11:00:00',
            'author': 'user2', 'text': 'Bonne ambiance'
        },
        {
            '_id': ObjectId(), 'profile_id': None,
            'url': 'https://twitter.com/post/3',
            'likes': '20', 'number_of_comments': '8',
            'date': '2024-06-03', 'created_at': None,
            'author': 'user3', 'text': 'Top'
        },
    ]

def test_clean_posts_returns_dataframe(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert isinstance(df, pd.DataFrame)

def test_clean_posts_removes_null_profile_id(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert df['profile_id'].isna().sum() == 0

def test_clean_posts_removes_null_date(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert df['date_collecte'].isna().sum() == 0

def test_clean_posts_nb_likes_is_int(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert df['nb_likes'].dtype == int

def test_clean_posts_no_negative_likes(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert (df['nb_likes'] >= 0).all()

def test_clean_posts_has_plateforme(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert 'plateforme' in df.columns
    assert 'Instagram' in df['plateforme'].values

def test_clean_posts_has_jour_collecte(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert 'jour_collecte' in df.columns

def test_clean_posts_has_mois_collecte(pubs_docs_sample):
    df = clean_posts(pubs_docs_sample)
    assert 'mois_collecte' in df.columns
