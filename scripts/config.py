"""
scripts/config.py — Alias vers src/config.py

Toutes les constantes et credentials sont définis dans src/config.py
qui lit le fichier .env. Ce fichier assure la compatibilité avec
les anciens scripts qui importaient depuis scripts/config.py.
"""

from src.config import *  # noqa: F401, F403
from src.config import (
    PG_HOST, PG_PORT, PG_USER, PG_PASSWORD, PG_DATABASE, PG_TIMEOUT, PG_URL,
    MONGO_HOST, MONGO_PORT, MONGO_USERNAME, MONGO_PASSWORD,
    MONGO_DATABASE, MONGO_AUTH_SRC, MONGO_TIMEOUT, MONGO_URI,
    COLLECTION_PROFILE, COLLECTION_PUBLICATION,
    PLATFORM_MAPPING,
    SCORE_WEIGHT_VOLUME, SCORE_WEIGHT_ENGAGEMENT, SCORE_WEIGHT_ENG_PER_MSG,
    SCORE_WEIGHT_PROFILS, SCORE_WEIGHT_PLATEFORMES, SCORE_WEIGHT_ABONNES,
    SCORE_WEIGHT_PUBLICATIONS, SCORE_WEIGHT_LIKES,
    PIPELINE_CONFIG,
)

# ── Alias de compatibilité ────────────────────────────────────────────────────

POSTGRES = {
    "host":     PG_HOST,
    "port":     PG_PORT,
    "user":     PG_USER,
    "password": PG_PASSWORD,
    "database": PG_DATABASE,
    "timeout":  PG_TIMEOUT,
}

POSTGRES_URI = PG_URL

MONGODB = {
    "host":     MONGO_HOST,
    "port":     MONGO_PORT,
    "username": MONGO_USERNAME,
    "password": MONGO_PASSWORD,
    "database": MONGO_DATABASE,
    "authSource": MONGO_AUTH_SRC,
    "timeout":  MONGO_TIMEOUT,
}

MONGODB_URI = MONGO_URI

COLLECTIONS = {
    "profiles":     COLLECTION_PROFILE,
    "publications": COLLECTION_PUBLICATION,
}

PLATEFORMES = PLATFORM_MAPPING

SCORE_WEIGHTS = {
    "nb_messages": SCORE_WEIGHT_VOLUME,
    "engagement":  SCORE_WEIGHT_ENGAGEMENT,
    "eng_par_msg": SCORE_WEIGHT_ENG_PER_MSG,
}

PRESENCE_WEIGHTS = {
    "nb_profils":      SCORE_WEIGHT_PROFILS,
    "nb_plateformes":  SCORE_WEIGHT_PLATEFORMES,
    "nb_abonnes":      SCORE_WEIGHT_ABONNES,
    "nb_publications": SCORE_WEIGHT_PUBLICATIONS,
    "total_likes":     SCORE_WEIGHT_LIKES,
}

PIPELINE = {**PIPELINE_CONFIG, "top_ecoles_limit": 20}
