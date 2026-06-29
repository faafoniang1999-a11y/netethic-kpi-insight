# ── Image de base ─────────────────────────────────────────────────────────────
FROM python:3.11-slim

# ── Métadonnées ───────────────────────────────────────────────────────────────
LABEL maintainer="Fatou Niang <fniang@axonedata.fr>"
LABEL description="Netethic KPI Insight — Pipeline ETL School Analytics"

# ── Variables d'environnement ─────────────────────────────────────────────────
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# ── Dossier de travail ────────────────────────────────────────────────────────
WORKDIR /app

# ── Dépendances système ───────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ── Dépendances Python ────────────────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Code source ───────────────────────────────────────────────────────────────
COPY src/       ./src/
COPY scripts/   ./scripts/
COPY flows/     ./flows/
COPY .env.example .env.example

# ── Dossiers de sortie ────────────────────────────────────────────────────────
RUN mkdir -p output/csv logs

# ── Point d'entrée ────────────────────────────────────────────────────────────
CMD ["python", "scripts/main.py"]
