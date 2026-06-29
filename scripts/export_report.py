"""
scripts/export_report.py — Export du rapport KPI en PDF, Word et/ou Excel

Usage:
    python scripts/export_report.py              # génère les 3 formats
    python scripts/export_report.py --format excel
    python scripts/export_report.py --format pdf
    python scripts/export_report.py --format word
    python scripts/export_report.py --format excel pdf
"""

import os
import sys
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from src.config import PIPELINE_CONFIG
from src.exporters.excel_exporter import ExcelExporter
from src.exporters.pdf_exporter   import PdfExporter
from src.exporters.word_exporter  import WordExporter


# ── Lecture des KPIs depuis les CSV générés par le pipeline ──

def load_kpis_from_csv(csv_dir: str = None) -> dict:
    csv_dir = csv_dir or PIPELINE_CONFIG["output_dir"]

    table_map = {
        "analytics_kpi1_profils":           "analytics_kpi1_profils.csv",
        "analytics_kpi1b_types_profils":    "analytics_kpi1b_types_profils.csv",
        "analytics_kpi2_messages":          "analytics_kpi2_messages.csv",
        "analytics_kpi3_top_plateformes":   "analytics_kpi3_top_plateformes.csv",
        "analytics_kpi4_evolution":         "analytics_kpi4_evolution.csv",
        "analytics_kpi5_couverture":        "analytics_kpi5_couverture.csv",
        "analytics_kpi6_croissance":        "analytics_kpi6_croissance.csv",
        "analytics_kpi7_classement_ecoles": "analytics_kpi7_classement_ecoles.csv",
    }

    kpis = {}
    for table_name, filename in table_map.items():
        path = os.path.join(csv_dir, filename)
        if os.path.exists(path):
            kpis[table_name] = pd.read_csv(path)
            print(f"  Chargé : {filename}  ({len(kpis[table_name]):,} lignes)")
        else:
            print(f"  Absent : {filename}")

    if not kpis:
        raise FileNotFoundError(
            f"Aucun fichier CSV trouvé dans '{csv_dir}'. "
            "Lancez d'abord le pipeline : python flows/scheduler.py"
        )
    return kpis


# ── CLI ───────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Export du rapport KPI en PDF, Word et/ou Excel",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--format",
        nargs="+",
        choices=["excel", "pdf", "word"],
        default=["excel", "pdf", "word"],
        help=(
            "Format(s) d'export (défaut : tous)\n"
            "  excel  → rapport_kpi.xlsx\n"
            "  pdf    → rapport_analyse.pdf\n"
            "  word   → rapport_analyse.docx\n"
        ),
    )
    parser.add_argument(
        "--csv-dir",
        default=None,
        help=f"Dossier source des CSV (défaut : {PIPELINE_CONFIG['output_dir']})",
    )
    args = parser.parse_args()

    print("=" * 55)
    print("  EXPORT RAPPORT — Netethic KPI Insight")
    print("=" * 55)

    print("\nChargement des KPIs...")
    kpis = load_kpis_from_csv(args.csv_dir)
    print(f"  {len(kpis)} table(s) chargée(s)\n")

    export_dir = PIPELINE_CONFIG["export_dir"]
    os.makedirs(export_dir, exist_ok=True)
    date_str   = datetime.now().strftime("%Y%m%d")
    generated  = []

    if "excel" in args.format:
        print("Génération Excel...")
        path = ExcelExporter().export(kpis, filename=f"rapport_{date_str}.xlsx")
        generated.append(path)

    if "pdf" in args.format:
        print("Génération PDF...")
        path = PdfExporter().export(kpis, filename=f"rapport_{date_str}.pdf")
        generated.append(path)

    if "word" in args.format:
        print("Génération Word...")
        path = WordExporter().export(kpis, filename=f"rapport_{date_str}.docx")
        generated.append(path)

    print("\n" + "=" * 55)
    print(f"  {len(generated)} fichier(s) généré(s) dans : {export_dir}/")
    for p in generated:
        print(f"    {os.path.basename(p)}")
    print("=" * 55)


if __name__ == "__main__":
    main()
