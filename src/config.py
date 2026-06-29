"""
src/config.py — Configuration centralisée du package src/
Toutes les constantes utilisées par les classes connectors, transformers et analytics.
Les credentials sont lus depuis le fichier .env (jamais en dur dans le code).
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# CONNEXION POSTGRESQL
# ============================================================

PG_HOST     = os.getenv("PG_HOST",     "10.45.0.2")
PG_PORT     = int(os.getenv("PG_PORT", "30500"))
PG_USER     = os.getenv("PG_USER",     "postgres")
PG_PASSWORD = os.getenv("PG_PASSWORD", "")
PG_DATABASE = os.getenv("PG_DATABASE", "webserver_prod_copy")
PG_TIMEOUT  = int(os.getenv("PG_TIMEOUT", "10"))

PG_URL = (
    f"postgresql+psycopg2://{PG_USER}:{PG_PASSWORD}"
    f"@{PG_HOST}:{PG_PORT}/{PG_DATABASE}"
)

# ============================================================
# CONNEXION MONGODB
# ============================================================

MONGO_HOST      = os.getenv("MONGO_HOST",     "10.45.0.2")
MONGO_PORT      = int(os.getenv("MONGO_PORT", "30596"))
MONGO_USERNAME  = os.getenv("MONGO_USERNAME", "")
MONGO_PASSWORD  = os.getenv("MONGO_PASSWORD", "")
MONGO_DATABASE  = os.getenv("MONGO_DATABASE", "crawlserverapi_prod_copy")
MONGO_AUTH_SRC  = os.getenv("MONGO_AUTH_SRC", "admin")
MONGO_TIMEOUT   = int(os.getenv("MONGO_TIMEOUT", "5000"))

MONGO_URI = (
    f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}"
    f"@{MONGO_HOST}:{MONGO_PORT}/{MONGO_DATABASE}"
    f"?authSource={MONGO_AUTH_SRC}"
)

# ============================================================
# COLLECTIONS MONGODB
# ============================================================

COLLECTION_PROFILE     = "profile"
COLLECTION_PUBLICATION = "publication"
COLLECTION_MEDIA       = "media"
COLLECTION_COMMENT     = "comment"
COLLECTION_DOMAIN      = "domain"

# ============================================================
# TABLES ANALYTICS POSTGRESQL
# ============================================================

ANALYTICS_TABLES = {
    "kpi1_profils":         "analytics_kpi1_profils",
    "kpi1b_types":          "analytics_kpi1b_types_profils",
    "kpi2_messages":        "analytics_kpi2_messages",
    "kpi3_top_plateformes": "analytics_kpi3_top_plateformes",
    "kpi4_evolution":       "analytics_kpi4_evolution",
    "kpi5_couverture":      "analytics_kpi5_couverture",
    "kpi6_croissance":      "analytics_kpi6_croissance",
    "kpi7_classement":      "analytics_kpi7_classement_ecoles",
}

# ============================================================
# PLATEFORMES — mapping domaine → nom affiché
# ============================================================

PLATFORM_MAPPING = {
    "facebook.com":    "Facebook",
    "instagram.com":   "Instagram",
    "twitter.com":     "Twitter/X",
    "x.com":           "Twitter/X",
    "linkedin.com":    "LinkedIn",
    "youtube.com":     "YouTube",
    "youtu.be":        "YouTube",
    "tiktok.com":      "TikTok",
    "snapchat.com":    "Snapchat",
    "pinterest.com":   "Pinterest",
    "threads.com":     "Threads",
    "threads.net":     "Threads",
    "tumblr.com":      "Tumblr",
    "vimeo.com":       "Vimeo",
    "dailymotion.com": "Dailymotion",
    "twitch.tv":       "Twitch",
    "reddit.com":      "Reddit",
}

UNKNOWN_PLATFORM = "Inconnu"
TIKTOK_PLATFORM  = "TikTok/Instagram (non resolu)"

# ============================================================
# POIDS — Score KPI 3 (top plateformes)
# ============================================================

SCORE_WEIGHT_VOLUME      = 0.50  # % volume de messages
SCORE_WEIGHT_ENGAGEMENT  = 0.30  # % engagement (likes + commentaires)
SCORE_WEIGHT_ENG_PER_MSG = 0.20  # % engagement par message

# ============================================================
# POIDS — Score KPI 7 (présence digitale par école)
# ============================================================

SCORE_WEIGHT_PROFILS      = 0.25
SCORE_WEIGHT_PLATEFORMES  = 0.20
SCORE_WEIGHT_ABONNES      = 0.20
SCORE_WEIGHT_PUBLICATIONS = 0.20
SCORE_WEIGHT_LIKES        = 0.15

# ============================================================
# ALERTES EMAIL (SMTP)
# ============================================================

SMTP_HOST     = os.getenv("SMTP_HOST",     "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER",     "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
ALERT_EMAIL_FROM = os.getenv("ALERT_EMAIL_FROM", SMTP_USER)
ALERT_EMAIL_TO   = os.getenv("ALERT_EMAIL_TO",   "")

# ============================================================
# PARAMÈTRES PIPELINE
# ============================================================

PIPELINE_CONFIG = {
    # Traitement
    "batch_size":               10000,
    "top_plateformes":          10,
    # Chemins
    "output_dir":               "output/csv",
    "fallback_dir":             "output/csv_fallback",
    "export_dir":               "output",
    "log_dir":                  "logs",
    "history_file":             "logs/run_history.json",
    # Logs
    "log_level":                "INFO",
    "max_history":              100,
    # Export
    "export_csv":               True,
    "export_postgres":          True,
    "export_reports":           True,
    # Monitoring
    "max_consecutive_failures": 3,
    # KPI 6 — Croissance mensuelle
    "kpi6_min_publications":    10,
    "kpi6_growth_clip":         500,
}
