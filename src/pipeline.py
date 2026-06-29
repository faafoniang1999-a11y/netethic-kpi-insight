"""
src/pipeline.py — Orchestrateur du pipeline ETL School Analytics

Utilise les classes orientées objet du package src/ :
    - MongoConnector     → extraction MongoDB
    - PostgresConnector  → extraction + chargement PostgreSQL
    - DataCleaner        → nettoyage et normalisation
    - SchoolMapper       → jointures inter-sources
    - KPICalculator      → calcul des 8 KPIs

Usage :
    from src.pipeline import run_pipeline
    run_pipeline()
"""

import os
import logging
from datetime import datetime

import pandas as pd

from src.config import PIPELINE_CONFIG, ANALYTICS_TABLES
from src.connectors.mongo_connector import MongoConnector
from src.connectors.postgres_connector import PostgresConnector
from src.transformers.cleaner import DataCleaner
from src.transformers.mapper import SchoolMapper
from src.analytics.kpi_calculator import KPICalculator
from src.nlp.pipeline_integration import NLPAnnotator

# ============================================================
# LOGGER
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("pipeline")


# ============================================================
# ÉTAPE 1 — CONNEXIONS
# ============================================================

def connect_sources() -> tuple:
    """
    Établit les connexions à PostgreSQL et MongoDB.

    Returns:
        (PostgresConnector, MongoConnector)

    Raises:
        ConnectionError si une connexion échoue
    """
    logger.info("Connexion à PostgreSQL...")
    try:
        pg = PostgresConnector()
        pg.connect()
        pg.test_connection()
        logger.info("PostgreSQL : connecté")
    except Exception as e:
        raise ConnectionError(f"PostgreSQL inaccessible : {e}")

    logger.info("Connexion à MongoDB...")
    try:
        mongo = MongoConnector()
        mongo.connect()
        nb_col = mongo.test_connection()
        logger.info(f"MongoDB : connecté ({nb_col} collections)")
    except Exception as e:
        raise ConnectionError(f"MongoDB inaccessible : {e}")

    return pg, mongo


# ============================================================
# ÉTAPE 2 — EXTRACTION
# ============================================================

def extract_posts(mongo: MongoConnector) -> pd.DataFrame:
    """
    Extrait les publications depuis MongoDB.

    Args:
        mongo: instance MongoConnector connectée

    Returns:
        DataFrame brut des publications
    """
    logger.info("Extraction des publications (MongoDB)...")
    df = mongo.read_publications()
    logger.info(f"Publications extraites : {len(df):,} documents")
    return df


def extract_profiles(mongo: MongoConnector) -> pd.DataFrame:
    """
    Extrait les profils depuis MongoDB.

    Args:
        mongo: instance MongoConnector connectée

    Returns:
        DataFrame brut des profils
    """
    logger.info("Extraction des profils (MongoDB)...")
    df = mongo.read_profiles()
    logger.info(f"Profils extraits : {len(df):,} documents")
    return df


def extract_schools(pg: PostgresConnector) -> pd.DataFrame:
    """
    Extrait le référentiel des écoles depuis PostgreSQL.

    Args:
        pg: instance PostgresConnector connectée

    Returns:
        DataFrame brut des écoles
    """
    logger.info("Extraction des écoles (PostgreSQL)...")
    df = pg.read_schools()
    logger.info(f"Écoles extraites : {len(df):,} lignes")
    return df


def extract_all(pg: PostgresConnector, mongo: MongoConnector) -> tuple:
    """
    Extrait toutes les données brutes.

    Returns:
        (df_schools, df_profiles, df_posts)
    """
    logger.info("--- Extraction complète ---")
    df_schools  = extract_schools(pg)
    df_profiles = extract_profiles(mongo)
    df_posts    = extract_posts(mongo)
    logger.info("--- Extraction terminée ---")
    return df_schools, df_profiles, df_posts


# ============================================================
# ÉTAPE 3 — TRANSFORMATION
# ============================================================

def clean_text(text: str) -> str:
    """
    Nettoie une chaîne de caractères (URLs, mentions, espaces).

    Args:
        text: texte brut

    Returns:
        texte nettoyé
    """
    return DataCleaner.clean_text(text)


def detect_school(df_profiles: pd.DataFrame, df_schools: pd.DataFrame) -> pd.DataFrame:
    """
    Filtre les profils pour ne garder que ceux rattachés
    à une école connue dans le référentiel PostgreSQL.

    Args:
        df_profiles: DataFrame des profils
        df_schools:  DataFrame des écoles

    Returns:
        DataFrame des profils filtrés
    """
    return SchoolMapper.filter_profiles_by_schools(df_profiles, df_schools)


def transform_all(
    df_schools_raw: pd.DataFrame,
    df_profiles_raw: pd.DataFrame,
    df_posts_raw: pd.DataFrame
) -> tuple:
    """
    Applique le nettoyage complet et construit le dataset enrichi.

    Returns:
        (df_schools, df_profiles, df_posts, df_enriched)
    """
    logger.info("--- Transformation ---")
    cleaner = DataCleaner()
    mapper  = SchoolMapper()

    df_schools  = cleaner.clean_schools(df_schools_raw)
    df_profiles = cleaner.clean_profiles(df_profiles_raw)
    df_posts    = cleaner.clean_publications(df_posts_raw)

    # Filtrage profils → écoles connues puis dataset enrichi
    df_profiles = detect_school(df_profiles, df_schools)
    df_enriched = mapper.build_enriched_publications(df_posts, df_profiles, df_schools)

    logger.info("--- Transformation terminée ---")
    return df_schools, df_profiles, df_posts, df_enriched


# ============================================================
# ÉTAPE 4 — CALCUL DES KPIs
# ============================================================

def compute_kpis(
    df_schools: pd.DataFrame,
    df_profiles: pd.DataFrame,
    df_enriched: pd.DataFrame
) -> dict:
    """
    Calcule les 8 KPIs de visibilité des écoles.

    Returns:
        dict {nom_table: DataFrame}
    """
    logger.info("--- Calcul des KPIs ---")
    calculator = KPICalculator()
    kpis = calculator.compute_all(df_schools, df_profiles, df_enriched)
    logger.info("--- KPIs calculés ---")
    return kpis


# ============================================================
# ÉTAPE 5 — CHARGEMENT
# ============================================================

def load_to_postgres(kpis: dict, pg: PostgresConnector) -> dict:
    """
    Écrit chaque KPI dans une table PostgreSQL (replace).

    Args:
        kpis: dict {nom_table: DataFrame}
        pg:   instance PostgresConnector connectée

    Returns:
        dict {nom_table: 'ok' | message d'erreur}
    """
    logger.info("Écriture dans PostgreSQL...")
    resultats = {}
    for table_name, df in kpis.items():
        try:
            n = pg.write_table(df, table_name)
            logger.info(f"  {table_name} → {n:,} lignes")
            resultats[table_name] = "ok"
        except Exception as e:
            logger.error(f"  {table_name} → ERREUR : {e}")
            resultats[table_name] = str(e)

    ok = sum(1 for v in resultats.values() if v == "ok")
    logger.info(f"PostgreSQL : {ok}/{len(kpis)} tables écrites")
    return resultats


def load_to_csv(kpis: dict, output_dir: str = None) -> None:
    """
    Exporte chaque KPI en fichier CSV.

    Args:
        kpis:       dict {nom_table: DataFrame}
        output_dir: répertoire de sortie
    """
    if output_dir is None:
        output_dir = PIPELINE_CONFIG["output_dir"]

    os.makedirs(output_dir, exist_ok=True)
    logger.info(f"Export CSV → {output_dir}/")

    for name, df in kpis.items():
        try:
            path = os.path.join(output_dir, f"{name}.csv")
            df.to_csv(path, index=False, encoding="utf-8-sig")
            logger.info(f"  {path} ({len(df):,} lignes)")
        except Exception as e:
            logger.error(f"  Export {name} : {e}")


def load_all(kpis: dict, pg: PostgresConnector) -> None:
    """
    Chargement complet : CSV + PostgreSQL.

    Args:
        kpis: dict {nom_table: DataFrame}
        pg:   instance PostgresConnector connectée
    """
    logger.info("--- Chargement ---")

    if PIPELINE_CONFIG["export_csv"]:
        load_to_csv(kpis)

    if PIPELINE_CONFIG["export_postgres"]:
        load_to_postgres(kpis, pg)

    logger.info("--- Chargement terminé ---")


# ============================================================
# PIPELINE PRINCIPAL
# ============================================================

def run_pipeline() -> bool:
    """
    Exécute le pipeline ETL complet School Analytics.

    Étapes :
        1. Connexions (PostgreSQL + MongoDB)
        2. Extraction des données brutes
        3. Nettoyage et transformation
        4. Calcul des KPIs
        5. Chargement (CSV + PostgreSQL)

    Returns:
        True si succès, False si erreur
    """
    debut = datetime.now()
    logger.info("=" * 60)
    logger.info("   SCHOOL ANALYTICS — PIPELINE src/")
    logger.info(f"   Début : {debut.strftime('%d/%m/%Y %H:%M:%S')}")
    logger.info("=" * 60)

    # 1. Connexions
    logger.info("ÉTAPE 1 — Connexions")
    try:
        pg, mongo = connect_sources()
    except ConnectionError as e:
        logger.error(f"Connexion impossible : {e}")
        return False

    # 2. Extraction
    logger.info("ÉTAPE 2 — Extraction")
    try:
        df_schools_raw, df_profiles_raw, df_posts_raw = extract_all(pg, mongo)
    except Exception as e:
        logger.error(f"Extraction échouée : {e}")
        return False

    # 3. Transformation
    logger.info("ÉTAPE 3 — Transformation")
    try:
        df_schools, df_profiles, df_posts, df_enriched = transform_all(
            df_schools_raw, df_profiles_raw, df_posts_raw
        )
    except Exception as e:
        logger.error(f"Transformation échouée : {e}")
        return False

    # 4. Annotation NLP WorkySafe
    logger.info("ÉTAPE 4 — Annotation NLP WorkySafe")
    try:
        nlp_annotator = NLPAnnotator()
        mongo_collection = mongo.client[mongo.db_name]["publication"]
        nlp_kpis = nlp_annotator.run(df_posts, update_mongo=True, mongo_collection=mongo_collection)
        logger.info(
            f"  Sensible : {nlp_kpis.get('kpi_workysafe_sensitive_rate', 0):.1%} | "
            f"Critique : {nlp_kpis.get('kpi_workysafe_critical_rate', 0):.1%}"
        )
    except Exception as e:
        logger.warning(f"Annotation NLP ignorée (modèle absent ?) : {e}")
        nlp_kpis = {}

    # 5. KPIs
    logger.info("ÉTAPE 5 — Calcul des KPIs")
    try:
        kpis = compute_kpis(df_schools, df_profiles, df_enriched)
    except Exception as e:
        logger.error(f"Calcul KPIs échoué : {e}")
        return False

    # 6. Chargement
    logger.info("ÉTAPE 6 — Chargement")
    try:
        load_all(kpis, pg)
    except Exception as e:
        logger.error(f"Chargement échoué : {e}")
        return False

    # Rapport final
    duree = (datetime.now() - debut).seconds
    logger.info("=" * 60)
    logger.info("   RAPPORT FINAL")
    logger.info("=" * 60)
    logger.info(f"  Écoles nettoyées       : {len(df_schools):,}")
    logger.info(f"  Profils nettoyés       : {len(df_profiles):,}")
    logger.info(f"  Publications nettoyées : {len(df_posts):,}")
    logger.info(f"  Dataset enrichi        : {len(df_enriched):,}")
    logger.info(f"  KPIs calculés          : {len(kpis)}")
    if nlp_kpis:
        logger.info(f"  NLP sensible           : {nlp_kpis.get('kpi_workysafe_sensitive_rate', 0):.1%}")
        logger.info(f"  NLP critique           : {nlp_kpis.get('kpi_workysafe_critical_rate', 0):.1%}")
    logger.info(f"  Durée totale           : {duree}s")
    logger.info(f"  Fin : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    logger.info("=" * 60)

    return True


# ============================================================
# POINT D'ENTRÉE
# ============================================================

if __name__ == "__main__":
    import sys
    succes = run_pipeline()
    sys.exit(0 if succes else 1)
