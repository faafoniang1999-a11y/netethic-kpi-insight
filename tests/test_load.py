"""
test_load.py — Tests unitaires du module load.py
Usage : pytest tests/test_load.py -v
"""

import pytest
import sys
import os
import pandas as pd
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from load import clean_for_sql, load_to_csv, load_to_postgres, verify_tables
from extract import connect_postgres


# ============================================================
# FIXTURES
# ============================================================

pytestmark = pytest.mark.integration


@pytest.fixture(scope='module')
def pg_engine():
    return connect_postgres()


@pytest.fixture
def sample_kpis():
    """KPIs de test avec donnees simples."""
    return {
        'test_kpi_ecoles': pd.DataFrame({
            'nom_ecole':    ['Ecole A', 'Ecole B', 'Ecole C'],
            'plateforme':   ['Instagram', 'Facebook', 'Twitter/X'],
            'nb_profils':   [10, 5, 8],
        }),
        'test_kpi_messages': pd.DataFrame({
            'plateforme':   ['Instagram', 'Facebook'],
            'nb_messages':  [1000, 500],
            'total_likes':  [5000, 2000],
        }),
    }


# ============================================================
# TEST CLEAN_FOR_SQL
# ============================================================

def test_clean_for_sql_converts_period():
    """Verifie que les colonnes Period sont converties en str."""
    df = pd.DataFrame({
        'mois': pd.period_range('2024-01', periods=3, freq='M'),
        'nb':   [10, 20, 30]
    })
    result = clean_for_sql(df)
    assert result['mois'].dtype == object or str(result['mois'].dtype).startswith('str')


def test_clean_for_sql_converts_object():
    """Verifie que les colonnes object sont nettoyees."""
    from bson import ObjectId
    df = pd.DataFrame({
        'id':  [ObjectId(), ObjectId()],
        'nom': ['Ecole A', 'Ecole B'],
    })
    result = clean_for_sql(df)
    assert result['id'].dtype == object or str(result['id'].dtype).startswith('str')


def test_clean_for_sql_preserves_int():
    """Verifie que les colonnes int sont preservees."""
    df = pd.DataFrame({'nb': [1, 2, 3]})
    result = clean_for_sql(df)
    assert result['nb'].dtype == int


def test_clean_for_sql_preserves_float():
    """Verifie que les colonnes float sont preservees."""
    df = pd.DataFrame({'score': [0.1, 0.5, 0.9]})
    result = clean_for_sql(df)
    assert result['score'].dtype == float


# ============================================================
# TEST LOAD_TO_CSV
# ============================================================

def test_load_to_csv_creates_files(sample_kpis):
    """Verifie que les fichiers CSV sont crees."""
    with tempfile.TemporaryDirectory() as tmpdir:
        load_to_csv(sample_kpis, output_dir=tmpdir)
        for name in sample_kpis.keys():
            path = os.path.join(tmpdir, f'{name}.csv')
            assert os.path.exists(path), f'Fichier manquant : {path}'


def test_load_to_csv_correct_content(sample_kpis):
    """Verifie que le contenu des CSV est correct."""
    with tempfile.TemporaryDirectory() as tmpdir:
        load_to_csv(sample_kpis, output_dir=tmpdir)
        path = os.path.join(tmpdir, 'test_kpi_ecoles.csv')
        df_recu = pd.read_csv(path)
        assert len(df_recu) == 3
        assert 'nom_ecole' in df_recu.columns
        assert 'nb_profils' in df_recu.columns


def test_load_to_csv_creates_output_dir(sample_kpis):
    """Verifie que le dossier de sortie est cree s'il n'existe pas."""
    with tempfile.TemporaryDirectory() as tmpdir:
        new_dir = os.path.join(tmpdir, 'nouveau_dossier')
        load_to_csv(sample_kpis, output_dir=new_dir)
        assert os.path.exists(new_dir)


# ============================================================
# TEST LOAD_TO_POSTGRES
# ============================================================

def test_load_to_postgres_returns_dict(sample_kpis, pg_engine):
    """Verifie que load_to_postgres retourne un dict de resultats."""
    resultats = load_to_postgres(sample_kpis, pg_engine)
    assert isinstance(resultats, dict)
    assert len(resultats) == len(sample_kpis)


def test_load_to_postgres_all_ok(sample_kpis, pg_engine):
    """Verifie que toutes les tables sont ecrites avec succes."""
    resultats = load_to_postgres(sample_kpis, pg_engine)
    for table, statut in resultats.items():
        assert statut == 'ok', f'Echec pour {table} : {statut}'


def test_load_to_postgres_tables_exist(sample_kpis, pg_engine):
    """Verifie que les tables existent apres ecriture."""
    from sqlalchemy import text
    load_to_postgres(sample_kpis, pg_engine)
    with pg_engine.connect() as conn:
        for table in sample_kpis.keys():
            result = conn.execute(
                text(f"SELECT COUNT(*) FROM information_schema.tables WHERE table_name = '{table}'")
            ).fetchone()
            assert result[0] > 0, f'Table non trouvee : {table}'


def test_load_to_postgres_correct_row_count(sample_kpis, pg_engine):
    """Verifie que le nombre de lignes est correct apres ecriture."""
    from sqlalchemy import text
    load_to_postgres(sample_kpis, pg_engine)
    with pg_engine.connect() as conn:
        n = conn.execute(text('SELECT COUNT(*) FROM public.test_kpi_ecoles')).fetchone()[0]
        assert n == 3


# ============================================================
# NETTOYAGE — Supprimer les tables de test
# ============================================================

def test_cleanup(pg_engine):
    """Supprime les tables de test apres les tests."""
    from sqlalchemy import text
    with pg_engine.begin() as conn:
        conn.execute(text('DROP TABLE IF EXISTS public.test_kpi_ecoles'))
        conn.execute(text('DROP TABLE IF EXISTS public.test_kpi_messages'))
    assert True
