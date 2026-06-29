"""
tasks.py — Prefect tasks for the School Analytics pipeline

Tasks:
    1. connect        — PostgreSQL + MongoDB connections
    2. extract        — raw data extraction
    3. transform      — cleaning, filtering, enrichment
    4. compute_kpis   — KPI calculation
    5. load_postgres  — load KPI tables into PostgreSQL
    6. fallback       — CSV backup when PostgreSQL is unavailable
"""

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prefect import task, get_run_logger
from prefect.cache_policies import NO_CACHE

from src.connectors.mongo_connector import MongoConnector
from src.connectors.postgres_connector import PostgresConnector
from src.transformers.cleaner import DataCleaner
from src.transformers.mapper import SchoolMapper
from src.analytics.kpi_calculator import KPICalculator
from src.exporters.excel_exporter import ExcelExporter
from src.exporters.pdf_exporter import PdfExporter
from src.exporters.word_exporter import WordExporter
from src.config import PIPELINE_CONFIG


# ── CONSTANTS ────────────────────────────────────────────────

FALLBACK_DIR = PIPELINE_CONFIG["fallback_dir"]


# ── TASK 1 : CONNECT ─────────────────────────────────────────

@task(
    name="[1/5] Connect to sources",
    tags=["connection", "infrastructure"],
    retries=3,
    retry_delay_seconds=30,
)
def connect():
    logger = get_run_logger()
    logger.info("━" * 50)
    logger.info("  STEP 1 — Connect to data sources")
    logger.info("━" * 50)

    try:
        pg = PostgresConnector()
        pg.connect()
        pg.test_connection()
        logger.info("  PostgreSQL : OK")
    except Exception as e:
        logger.error(f"  PostgreSQL connection failed: {e}")
        raise

    try:
        mongo = MongoConnector()
        mongo.connect()
        collection_count = mongo.test_connection()
        logger.info(f"  MongoDB    : OK  ({collection_count} collections)")
    except Exception as e:
        logger.error(f"  MongoDB connection failed: {e}")
        raise

    return pg, mongo


# ── TASK 2 : EXTRACT ─────────────────────────────────────────

@task(
    name="[2/5] Extract data",
    tags=["extraction", "etl"],
    retries=2,
    retry_delay_seconds=60,
    cache_policy=NO_CACHE,
)
def extract(pg: PostgresConnector, mongo: MongoConnector):
    logger = get_run_logger()
    logger.info("━" * 50)
    logger.info("  STEP 2 — Extract raw data")
    logger.info("━" * 50)

    schools      = pg.read_schools()
    profiles     = mongo.read_profiles()
    publications = mongo.read_publications()

    logger.info(f"  Schools      : {len(schools):>6,} rows  (PostgreSQL)")
    logger.info(f"  Profiles     : {len(profiles):>6,} rows  (MongoDB)")
    logger.info(f"  Publications : {len(publications):>6,} rows  (MongoDB)")

    return schools, profiles, publications


# ── TASK 3 : TRANSFORM ───────────────────────────────────────

@task(
    name="[3/5] Transform & clean",
    tags=["transformation", "etl"],
)
def transform(raw_schools, raw_profiles, raw_publications):
    logger = get_run_logger()
    logger.info("━" * 50)
    logger.info("  STEP 3 — Transform & clean")
    logger.info("━" * 50)

    cleaner = DataCleaner()
    mapper  = SchoolMapper()

    schools      = cleaner.clean_schools(raw_schools)
    profiles     = cleaner.clean_profiles(raw_profiles)
    publications = cleaner.clean_publications(raw_publications)

    logger.info(f"  Schools cleaned  : {len(schools):,}")

    profiles = SchoolMapper.filter_profiles_by_schools(profiles, schools)
    logger.info(f"  Profiles filtered: {len(profiles):,}  (linked to schools)")

    enriched = mapper.build_enriched_publications(publications, profiles, schools)
    logger.info(f"  Enriched dataset : {len(enriched):,} rows")

    return schools, profiles, publications, enriched


# ── TASK 4 : COMPUTE KPIs ────────────────────────────────────

@task(
    name="[4/5] Compute KPIs",
    tags=["kpi", "analytics"],
)
def compute_kpis(schools, profiles, enriched):
    logger = get_run_logger()
    logger.info("━" * 50)
    logger.info("  STEP 4 — Compute KPIs")
    logger.info("━" * 50)

    calculator = KPICalculator()
    kpis = calculator.compute_all(schools, profiles, enriched)

    for i, (name, df) in enumerate(kpis.items(), 1):
        logger.info(f"  KPI {i} — {name:<40} {len(df):>6,} rows")

    logger.info(f"  Total: {len(kpis)} KPIs computed")
    return kpis


# ── TASK 5 : LOAD POSTGRES ───────────────────────────────────

@task(
    name="[5/5] Load PostgreSQL",
    tags=["load", "postgresql", "etl"],
    retries=2,
    retry_delay_seconds=30,
    cache_policy=NO_CACHE,
)
def load_postgres(kpis: dict, pg: PostgresConnector):
    logger = get_run_logger()
    logger.info("━" * 50)
    logger.info("  STEP 5 — Load KPIs into PostgreSQL")
    logger.info("━" * 50)

    failed = []
    for table_name, df in kpis.items():
        try:
            n = pg.write_table(df, table_name)
            logger.info(f"  OK  {table_name:<45} {n:>6,} rows")
        except Exception as e:
            logger.error(f"  ERR {table_name:<45} {e}")
            failed.append(table_name)

    logger.info(f"  Result: {len(kpis) - len(failed)}/{len(kpis)} tables loaded")

    if failed:
        raise RuntimeError(f"Load failed for: {failed}")


# ── TASK 6 : EXPORT REPORTS ──────────────────────────────────

@task(name="[6/6] Export reports", tags=["export", "report"], cache_policy=NO_CACHE)
def export_reports(kpis: dict) -> list:
    """Generate PDF, Excel and Word reports from computed KPIs."""
    logger    = get_run_logger()
    logger.info("━" * 50)
    logger.info("  STEP 6 — Export reports (PDF / Excel / Word)")
    logger.info("━" * 50)

    date_str  = datetime.now().strftime("%Y%m%d")
    generated = []

    for exporter_cls, ext in [
        (ExcelExporter, "xlsx"),
        (PdfExporter,   "pdf"),
        (WordExporter,  "docx"),
    ]:
        fname = f"rapport_{date_str}.{ext}"
        try:
            path = exporter_cls().export(kpis, filename=fname)
            logger.info(f"  OK  {fname}")
            generated.append(path)
        except Exception as e:
            logger.error(f"  ERR {fname} : {e}")

    logger.info(f"  {len(generated)}/3 report(s) generated")
    return generated


# ── TASK 7 : FALLBACK ────────────────────────────────────────

@task(name="Fallback — CSV backup", cache_policy=NO_CACHE)
def fallback(kpis: dict):
    """Save KPIs as CSV when PostgreSQL is unavailable."""
    logger    = get_run_logger()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    directory = os.path.join(FALLBACK_DIR, timestamp)
    os.makedirs(directory, exist_ok=True)

    logger.warning(f"FALLBACK: saving CSV backup to {directory}/")
    for name, df in kpis.items():
        try:
            df.to_csv(os.path.join(directory, f"{name}.csv"), index=False, encoding="utf-8-sig")
            logger.info(f"  Saved: {name}.csv")
        except Exception as e:
            logger.error(f"  Failed to save {name}.csv: {e}")

    logger.warning("CSV backup saved — manual load into PostgreSQL required.")
    return directory
