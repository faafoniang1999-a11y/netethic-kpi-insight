"""
test_extract.py — Tests unitaires du module extract.py
Usage : pytest tests/test_extract.py -v
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from extract import connect_postgres, connect_mongodb, extract_schools, extract_profiles, extract_posts


# ============================================================
# FIXTURES — Connexions partagees
# ============================================================

pytestmark = pytest.mark.integration


@pytest.fixture(scope='module')
def pg_engine():
    """Connexion PostgreSQL partagee pour tous les tests."""
    engine = connect_postgres()
    yield engine


@pytest.fixture(scope='module')
def mongo_db():
    """Connexion MongoDB partagee pour tous les tests."""
    db = connect_mongodb()
    yield db


# ============================================================
# TEST CONNEXIONS
# ============================================================

def test_connect_postgres_success(pg_engine):
    """Verifie que la connexion PostgreSQL est etablie."""
    assert pg_engine is not None


def test_connect_mongodb_success(mongo_db):
    """Verifie que la connexion MongoDB est etablie."""
    assert mongo_db is not None


# ============================================================
# TEST EXTRACT_SCHOOLS
# ============================================================

def test_extract_schools_returns_dataframe(pg_engine):
    """Verifie que extract_schools retourne un DataFrame."""
    import pandas as pd
    df = extract_schools(pg_engine)
    assert isinstance(df, pd.DataFrame)


def test_extract_schools_not_empty(pg_engine):
    """Verifie que le DataFrame ecoles n'est pas vide."""
    df = extract_schools(pg_engine)
    assert len(df) > 0


def test_extract_schools_required_columns(pg_engine):
    """Verifie que les colonnes obligatoires sont presentes."""
    df = extract_schools(pg_engine)
    colonnes_requises = ['school_id', 'nom_ecole', 'ville', 'type_etablissement']
    for col in colonnes_requises:
        assert col in df.columns, f'Colonne manquante : {col}'


def test_extract_schools_no_duplicate_ids(pg_engine):
    """Verifie qu'il n'y a pas de school_id en doublon."""
    df = extract_schools(pg_engine)
    assert df['school_id'].duplicated().sum() == 0


# ============================================================
# TEST EXTRACT_PROFILES
# ============================================================

def test_extract_profiles_returns_list(mongo_db):
    """Verifie que extract_profiles retourne une liste."""
    docs = extract_profiles(mongo_db)
    assert isinstance(docs, list)


def test_extract_profiles_not_empty(mongo_db):
    """Verifie que la liste des profils n'est pas vide."""
    docs = extract_profiles(mongo_db)
    assert len(docs) > 0


def test_extract_profiles_has_school_id(mongo_db):
    """Verifie que les profils ont un champ school_id."""
    docs = extract_profiles(mongo_db)
    sample = docs[0]
    assert 'school_id' in sample


def test_extract_profiles_has_url(mongo_db):
    """Verifie que les profils ont un champ url."""
    docs = extract_profiles(mongo_db)
    sample = docs[0]
    assert 'url' in sample


# ============================================================
# TEST EXTRACT_POSTS
# ============================================================

def test_extract_posts_returns_list(mongo_db):
    """Verifie que extract_posts retourne une liste."""
    docs = extract_posts(mongo_db)
    assert isinstance(docs, list)


def test_extract_posts_not_empty(mongo_db):
    """Verifie que la liste des publications n'est pas vide."""
    docs = extract_posts(mongo_db)
    assert len(docs) > 0


def test_extract_posts_has_profile_id(mongo_db):
    """Verifie que les publications ont un champ profile_id."""
    docs = extract_posts(mongo_db)
    sample = docs[0]
    assert 'profile_id' in sample


def test_extract_posts_has_created_at(mongo_db):
    """Verifie que les publications ont un champ created_at."""
    docs = extract_posts(mongo_db)
    sample = docs[0]
    assert 'created_at' in sample
