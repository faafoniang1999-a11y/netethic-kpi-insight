"""
api_export.py — API FastAPI pour la génération de rapports KPI

Endpoints :
    GET /export/excel  → rapport_YYYYMMDD.xlsx
    GET /export/pdf    → rapport_YYYYMMDD.pdf
    GET /export/word   → rapport_YYYYMMDD.docx
    GET /              → page HTML avec boutons de téléchargement

Usage :
    python scripts/api_export.py
    Puis ouvrir http://localhost:8000
"""

import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
import uvicorn

from scripts.export_report import load_kpis_from_csv
from src.exporters.excel_exporter import ExcelExporter
from src.exporters.pdf_exporter   import PdfExporter
from src.exporters.word_exporter  import WordExporter
from src.config import PIPELINE_CONFIG

app = FastAPI(title="Netethic KPI — Export Rapports", version="1.0.0")

EXPORT_DIR = PIPELINE_CONFIG["export_dir"]


# ── PAGE D'ACCUEIL ────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <title>Export Rapports KPI</title>
        <style>
            body { font-family: Inter, sans-serif; background: #f0f4ff;
                   display: flex; justify-content: center; align-items: center;
                   min-height: 100vh; margin: 0; }
            .card { background: white; border-radius: 16px; padding: 2.5rem 3rem;
                    box-shadow: 0 8px 32px rgba(21,101,192,0.12); text-align: center;
                    max-width: 420px; width: 100%; }
            h1 { color: #0d1b2a; font-size: 1.4rem; margin-bottom: 0.4rem; }
            p  { color: #6b7a8d; font-size: 0.9rem; margin-bottom: 2rem; }
            .btn { display: block; width: 100%; padding: 0.85rem;
                   border-radius: 8px; font-size: 1rem; font-weight: 600;
                   text-decoration: none; margin-bottom: 0.75rem;
                   cursor: pointer; border: none; transition: opacity 0.2s; }
            .btn:hover { opacity: 0.85; }
            .excel { background: #1d6f42; color: white; }
            .pdf   { background: #c0392b; color: white; }
            .word  { background: #1565c0; color: white; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Export Rapport KPI</h1>
            <p>Générer et télécharger le rapport analytique</p>
            <a class="btn excel" href="/export/excel">Télécharger Excel (.xlsx)</a>
            <a class="btn pdf"   href="/export/pdf">Télécharger PDF (.pdf)</a>
            <a class="btn word"  href="/export/word">Télécharger Word (.docx)</a>
        </div>
    </body>
    </html>
    """


# ── EXPORTS ───────────────────────────────────────────────────

def _generate(exporter_cls, ext: str) -> str:
    """Génère le rapport et retourne le chemin du fichier."""
    try:
        kpis = load_kpis_from_csv()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    os.makedirs(EXPORT_DIR, exist_ok=True)
    filename = f"rapport_{datetime.now().strftime('%Y%m%d')}.{ext}"
    path = exporter_cls().export(kpis, filename=filename)
    return path


@app.get("/export/excel")
def export_excel():
    path = _generate(ExcelExporter, "xlsx")
    return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        filename=os.path.basename(path))


@app.get("/export/pdf")
def export_pdf():
    path = _generate(PdfExporter, "pdf")
    return FileResponse(path, media_type="application/pdf",
                        filename=os.path.basename(path))


@app.get("/export/word")
def export_word():
    path = _generate(WordExporter, "docx")
    return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        filename=os.path.basename(path))


# ── POINT D'ENTRÉE ────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run("api_export:app", host="0.0.0.0", port=8001, reload=False)
