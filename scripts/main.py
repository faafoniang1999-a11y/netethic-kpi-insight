"""
main.py — Pipeline principal School Analytics
Orchestre toutes les etapes : extraction, transformation, chargement

Usage:
    python main.py

Structure:
    config.py   → Parametres de configuration
    logger.py   → Configuration du logging
    extract.py  → Extraction depuis PostgreSQL et MongoDB
    transform.py→ Nettoyage, enrichissement et calcul des KPIs
    load.py     → Export CSV et ecriture PostgreSQL
    main.py     → Orchestration du pipeline complet
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime

from config import PIPELINE
from logger import get_logger
from extract import connect_postgres, connect_mongodb, extract_all
from transform import clean_schools, clean_profiles, clean_posts, enrich_posts, compute_all_kpis
from load import load_all

logger = get_logger('main')


def run_pipeline():
    """
    Execution du pipeline complet School Analytics.
    
    Etapes :
        1. Connexions aux bases de donnees
        2. Extraction des donnees brutes
        3. Nettoyage et transformation
        4. Calcul des KPIs
        5. Chargement (CSV + PostgreSQL)
        6. Rapport final
    
    Returns:
        bool: True si succes, False si echec
    """
    debut = datetime.now()

    logger.info('=' * 60)
    logger.info('   SCHOOL ANALYTICS — PIPELINE COMPLET')
    logger.info(f'   Debut : {debut.strftime("%d/%m/%Y %H:%M:%S")}')
    logger.info('=' * 60)

    # ──────────────────────────────────────────────────────────
    # ETAPE 1 — CONNEXIONS
    # ──────────────────────────────────────────────────────────
    logger.info('ETAPE 1 — Connexions aux bases de donnees')
    try:
        pg_engine = connect_postgres()
        mongo_db  = connect_mongodb()
    except ConnectionError as e:
        logger.error(f'Connexion impossible : {e}')
        logger.error('Pipeline interrompu.')
        return False

    # ──────────────────────────────────────────────────────────
    # ETAPE 2 — EXTRACTION
    # ──────────────────────────────────────────────────────────
    logger.info('ETAPE 2 — Extraction des donnees brutes')
    try:
        df_ecoles_brut, profils_docs, pubs_docs = extract_all(pg_engine, mongo_db)
    except Exception as e:
        logger.error(f'Extraction echouee : {e}')
        return False

    # ──────────────────────────────────────────────────────────
    # ETAPE 3 — NETTOYAGE ET TRANSFORMATION
    # ──────────────────────────────────────────────────────────
    logger.info('ETAPE 3 — Nettoyage et transformation')
    try:
        df_ecoles  = clean_schools(df_ecoles_brut)
        school_ids = set(df_ecoles['school_id'].unique())

        df_profils = clean_profiles(profils_docs, school_ids)
        df_pubs    = clean_posts(pubs_docs)
        df_enrichi = enrich_posts(df_pubs, df_profils, df_ecoles)
    except Exception as e:
        logger.error(f'Nettoyage echoue : {e}')
        return False

    # ──────────────────────────────────────────────────────────
    # ETAPE 4 — CALCUL DES KPIs
    # ──────────────────────────────────────────────────────────
    logger.info('ETAPE 4 — Calcul des KPIs')
    try:
        kpis = compute_all_kpis(df_ecoles, df_profils, df_pubs, df_enrichi)
    except Exception as e:
        logger.error(f'Calcul KPIs echoue : {e}')
        return False

    # ──────────────────────────────────────────────────────────
    # ETAPE 5 — CHARGEMENT
    # ──────────────────────────────────────────────────────────
    logger.info('ETAPE 5 — Chargement (CSV + PostgreSQL)')
    try:
        load_all(kpis, pg_engine)
    except Exception as e:
        logger.error(f'Chargement echoue : {e}')
        return False

    # ──────────────────────────────────────────────────────────
    # ETAPE 6 — RAPPORT FINAL
    # ──────────────────────────────────────────────────────────
    duree = (datetime.now() - debut).seconds

    logger.info('=' * 60)
    logger.info('   RAPPORT FINAL')
    logger.info('=' * 60)
    logger.info(f'  Ecoles nettoyees         : {len(df_ecoles):,}')
    logger.info(f'  Profils nettoyes         : {len(df_profils):,}')
    logger.info(f'  Publications nettoyees   : {len(df_pubs):,}')
    logger.info(f'  Dataset enrichi          : {len(df_enrichi):,}')
    logger.info(f'  Plateformes couvertes    : {df_pubs["plateforme"].nunique()}')
    logger.info(f'  KPIs calcules            : {len(kpis)}')
    logger.info(f'  CSV exportes             : {PIPELINE["output_dir"]}/')
    logger.info(f'  Metabase                 : http://localhost:3000')
    logger.info(f'  Duree totale             : {duree}s')
    logger.info(f'  Fin                      : {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}')
    logger.info('=' * 60)

    return True


# ============================================================
# POINT D'ENTREE
# ============================================================

if __name__ == '__main__':
    succes = run_pipeline()
    sys.exit(0 if succes else 1)
