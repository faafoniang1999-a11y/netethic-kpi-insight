"""
extract.py — Module d'extraction des donnees brutes
Responsabilite : connection aux bases et charger les donnees brutes
"""

import pandas as pd
from sqlalchemy import create_engine, text
from pymongo import MongoClient

from config import POSTGRES, POSTGRES_URI, MONGODB, MONGODB_URI, COLLECTIONS
from logger import get_logger

logger = get_logger('extract')


# ============================================================
# CONNEXIONS
# ============================================================

def connect_postgres():
    """
    Etablir la connexion a PostgreSQL.
    
    Returns:
        sqlalchemy.Engine
    
    Raises:
        ConnectionError si la connexion echoue
    """
    try:
        engine = create_engine(
            POSTGRES_URI,
            connect_args={'connect_timeout': POSTGRES['timeout']}
        )
        with engine.connect() as conn:
            conn.execute(text('SELECT 1'))
        logger.info('PostgreSQL connecte')
        return engine
    except Exception as e:
        logger.error(f'Connexion PostgreSQL echouee : {e}')
        raise ConnectionError(f'PostgreSQL : {e}')


def connect_mongodb():
    """
    Etablir la connexion a MongoDB.
    
    Returns:
        pymongo.database.Database
    
    Raises:
        ConnectionError si la connexion echoue
    """
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=MONGODB['timeout'])
        db = client[MONGODB['database']]
        client.admin.command('ping')
        logger.info('MongoDB connecte')
        return db
    except Exception as e:
        logger.error(f'Connexion MongoDB echouee : {e}')
        raise ConnectionError(f'MongoDB : {e}')


# ============================================================
# EXTRACTION POSTGRESQL
# ============================================================

def extract_schools(engine) -> pd.DataFrame:
    """
    Extraire le referentiel des ecoles depuis PostgreSQL.
    
    Args:
        engine: SQLAlchemy engine
    
    Returns:
        pd.DataFrame avec les colonnes ecoles
    """
    logger.info('Extraction des ecoles depuis PostgreSQL...')
    try:
        df = pd.read_sql("""
            SELECT
                id              AS school_id,
                name            AS nom_ecole,
                name_fr         AS nom_ecole_fr,
                city            AS ville,
                adress          AS adresse,
                postal_code     AS code_postal,
                category        AS type_etablissement,
                website         AS site_web,
                email           AS email_contact,
                phone           AS telephone,
                latitude,
                longitude,
                received_by_crawlserver AS collecte_active,
                school_toxicity AS score_toxicite
            FROM schools_school
            ORDER BY name;
        """, engine)
        logger.info(f'Ecoles extraites : {len(df):,} lignes')
        return df
    except Exception as e:
        logger.error(f'Extraction ecoles echouee : {e}')
        raise


# ============================================================
# EXTRACTION MONGODB
# ============================================================

def extract_profiles(db) -> list:
    """
    Extraire les profils depuis MongoDB.
    
    Args:
        db: pymongo Database
    
    Returns:
        list de documents MongoDB
    """
    logger.info('Extraction des profils depuis MongoDB...')
    try:
        docs = list(db[COLLECTIONS['profiles']].find(
            {'school_id': {'$exists': True, '$not': {'$size': 0}}},
            {
                '_id': 1, 'url': 1, 'type': 1, 'name': 1, 'pseudo': 1,
                'school_id': 1, 'nb_followers': 1, 'nb_followings': 1,
                'enabled': 1, 'private': 1, 'certitude': 1, 'created_at': 1
            }
        ))
        logger.info(f'Profils extraits : {len(docs):,} documents')
        return docs
    except Exception as e:
        logger.error(f'Extraction profils echouee : {e}')
        raise


def extract_posts(db) -> list:
    """
    Extraire les publications depuis MongoDB.
    
    Args:
        db: pymongo Database
    
    Returns:
        list de documents MongoDB
    """
    logger.info('Extraction des publications depuis MongoDB...')
    try:
        docs = list(db[COLLECTIONS['publications']].find(
            {},
            {
                '_id': 1, 'profile_id': 1, 'text': 1, 'likes': 1,
                'number_of_comments': 1, 'url': 1, 'date': 1,
                'author': 1, 'created_at': 1
            }
        ))
        logger.info(f'Publications extraites : {len(docs):,} documents')
        return docs
    except Exception as e:
        logger.error(f'Extraction publications echouee : {e}')
        raise


def extract_all(engine, db) -> tuple:
    """
    Extraire toutes les donnees brutes.
    
    Args:
        engine: SQLAlchemy engine PostgreSQL
        db: pymongo Database MongoDB
    
    Returns:
        tuple (df_ecoles, profils_docs, pubs_docs)
    """
    logger.info('--- Debut extraction complete ---')
    df_ecoles   = extract_schools(engine)
    profils_docs = extract_profiles(db)
    pubs_docs    = extract_posts(db)
    logger.info('--- Extraction complete terminee ---')
    return df_ecoles, profils_docs, pubs_docs
