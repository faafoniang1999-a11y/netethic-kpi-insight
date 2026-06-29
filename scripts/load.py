"""
load.py — Module de chargement des donnees analytics
Responsabilite : Exporter les KPIs en CSV et les ecrire dans PostgreSQL
"""

import os
import pandas as pd
import pandas.api.types as pat

from config import PIPELINE
from logger import get_logger

logger = get_logger('load')


# ============================================================
# NETTOYAGE POUR SQL
# ============================================================

def clean_for_sql(df: pd.DataFrame) -> pd.DataFrame:
    """
    Preparer un DataFrame pour l'ecriture dans PostgreSQL.
    Convertir les types incompatibles (Period, datetimetz, ObjectId).
    
    Args:
        df: DataFrame a nettoyer
    
    Returns:
        DataFrame compatible SQLAlchemy
    """
    df = df.copy()
    for col in df.columns:
        series = df[col]
        if isinstance(series.dtype, pd.PeriodDtype):
            df[col] = series.astype(str)
        elif pat.is_datetime64_any_dtype(series):
            try:
                df[col] = series.dt.tz_localize(None)
            except TypeError:
                df[col] = series.dt.tz_convert(None)
        elif series.dtype == object:
            df[col] = series.astype(str)
    return df


# ============================================================
# EXPORT CSV
# ============================================================

def load_to_csv(kpis: dict, output_dir: str = None) -> None:
    """
    Exporter chaque KPI en fichier CSV.
    
    Args:
        kpis: dict {nom_table: DataFrame}
        output_dir: Repertoire de sortie (defaut: config PIPELINE['output_dir'])
    """
    if output_dir is None:
        output_dir = PIPELINE['output_dir']

    os.makedirs(output_dir, exist_ok=True)
    logger.info(f'Export CSV vers {output_dir}/')

    for name, df in kpis.items():
        try:
            path = os.path.join(output_dir, f'{name}.csv')
            df.to_csv(path, index=False, encoding='utf-8-sig')
            logger.info(f'  ✅ {path} ({len(df):,} lignes)')
        except Exception as e:
            logger.error(f'  ❌ Export CSV {name} : {e}')


# ============================================================
# EXPORT POSTGRESQL
# ============================================================

def load_to_postgres(kpis: dict, engine, schema: str = 'public') -> dict:
    """
    Ecrire chaque KPI dans une table PostgreSQL.
    
    Args:
        kpis: dict {nom_table: DataFrame}
        engine: SQLAlchemy engine
        schema: Schema PostgreSQL (defaut: 'public')
    
    Returns:
        dict {nom_table: statut} ('ok' ou message d'erreur)
    """
    logger.info('Ecriture dans PostgreSQL...')
    resultats = {}

    for table_name, df in kpis.items():
        try:
            df_export = clean_for_sql(df)
            with engine.begin() as conn:
                df_export.to_sql(
                    table_name, conn,
                    if_exists='replace',
                    index=False,
                    schema=schema
                )
            logger.info(f'  ✅ {table_name} ({len(df_export):,} lignes)')
            resultats[table_name] = 'ok'
        except Exception as e:
            logger.error(f'  ❌ {table_name} : {e}')
            resultats[table_name] = str(e)

    ok = sum(1 for v in resultats.values() if v == 'ok')
    logger.info(f'PostgreSQL : {ok}/{len(kpis)} tables ecrites')
    return resultats


# ============================================================
# VERIFICATION
# ============================================================

def verify_tables(kpis: dict, engine) -> None:
    """
    Verifier que toutes les tables existent et contiennent des donnees.
    
    Args:
        kpis: dict {nom_table: DataFrame}
        engine: SQLAlchemy engine
    """
    from sqlalchemy import text
    logger.info('Verification des tables PostgreSQL...')

    with engine.connect() as conn:
        for table_name in kpis.keys():
            try:
                n = conn.execute(text(f'SELECT COUNT(*) FROM public.{table_name}')).fetchone()[0]
                logger.info(f'  ✅ {table_name:<45} → {n:,} lignes')
            except Exception as e:
                logger.error(f'  ❌ {table_name:<45} → {e}')


# ============================================================
# CHARGEMENT COMPLET
# ============================================================

def load_all(kpis: dict, engine) -> None:
    """
    Executer le chargement complet : CSV + PostgreSQL + verification.
    
    Args:
        kpis: dict {nom_table: DataFrame}
        engine: SQLAlchemy engine
    """
    logger.info('--- Debut chargement complet ---')

    if PIPELINE['export_csv']:
        load_to_csv(kpis)

    if PIPELINE['export_postgres']:
        load_to_postgres(kpis, engine)
        verify_tables(kpis, engine)

    logger.info('--- Chargement complet termine ---')
