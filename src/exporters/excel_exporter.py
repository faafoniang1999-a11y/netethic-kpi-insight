"""
src/exporters/excel_exporter.py
ExcelExporter — export des 8 KPIs vers un fichier Excel formaté.
"""

import os
import logging
import pandas as pd
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from src.config import PIPELINE_CONFIG

logger = logging.getLogger(__name__)

# ── Styles ────────────────────────────────────────────────────
_HEADER_FILL  = PatternFill("solid", fgColor="0D1B2A")
_HEADER_FONT  = Font(color="FFFFFF", bold=True, size=10)
_ALT_FILL     = PatternFill("solid", fgColor="EEF3FD")
_BORDER       = Border(bottom=Side(style="thin", color="D0D7E5"))
_CENTER       = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT         = Alignment(horizontal="left",   vertical="center")

# ── Noms courts des feuilles (max 31 caractères) ──────────────
_SHEET_NAMES = {
    "analytics_kpi1_profils":           "KPI1 — Profils",
    "analytics_kpi1b_types_profils":    "KPI1b — Types",
    "analytics_kpi2_messages":          "KPI2 — Messages",
    "analytics_kpi3_top_plateformes":   "KPI3 — Top plateformes",
    "analytics_kpi4_evolution":         "KPI4 — Évolution",
    "analytics_kpi5_couverture":        "KPI5 — Couverture",
    "analytics_kpi6_croissance":        "KPI6 — Croissance",
    "analytics_kpi7_classement_ecoles": "KPI7 — Classement",
}


class ExcelExporter:
    """
    Exporte le dictionnaire des KPIs dans un fichier Excel multi-feuilles.
    Chaque KPI = une feuille formatée.
    Une feuille Résumé récapitule les chiffres clés.
    """

    def __init__(self, export_dir: str = None):
        self.export_dir = export_dir or PIPELINE_CONFIG["export_dir"]

    # ------------------------------------------------------------------
    # Point d'entrée public
    # ------------------------------------------------------------------

    def export(self, kpis: dict, filename: str = "rapport_kpi.xlsx") -> str:
        """
        Exporte les KPIs dans un fichier Excel.
        Retourne le chemin absolu du fichier généré.
        """
        os.makedirs(self.export_dir, exist_ok=True)
        path = os.path.join(self.export_dir, filename)

        try:
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                self._write_summary(writer, kpis)
                for table_name, df in kpis.items():
                    sheet = _SHEET_NAMES.get(table_name, table_name[:31])
                    df.to_excel(writer, sheet_name=sheet, index=False)
                    self._format_sheet(writer.sheets[sheet], df)

            logger.info("Excel export : %s", path)
            print(f"  Excel : {path}")
            return path

        except Exception as e:
            logger.error("Excel export failed : %s", e)
            raise

    # ------------------------------------------------------------------
    # Feuille résumé
    # ------------------------------------------------------------------

    def _write_summary(self, writer: pd.ExcelWriter, kpis: dict) -> None:
        kpi2 = kpis.get("analytics_kpi2_messages", pd.DataFrame())
        kpi7 = kpis.get("analytics_kpi7_classement_ecoles", pd.DataFrame())

        total_pubs     = int(kpi2["nb_messages"].sum())    if "nb_messages"    in kpi2.columns else 0
        total_likes    = int(kpi2["total_likes"].sum())    if "total_likes"    in kpi2.columns else 0
        nb_ecoles      = len(kpi7)                         if not kpi7.empty   else 0
        nb_plateformes = len(kpi2)                         if not kpi2.empty   else 0

        summary = pd.DataFrame([
            {"Indicateur": "Publications totales",   "Valeur": f"{total_pubs:,}"},
            {"Indicateur": "Total likes",            "Valeur": f"{total_likes:,}"},
            {"Indicateur": "Établissements analysés","Valeur": nb_ecoles},
            {"Indicateur": "Plateformes couvertes",  "Valeur": nb_plateformes},
            {"Indicateur": "Tables KPI générées",    "Valeur": len(kpis)},
        ])

        summary.to_excel(writer, sheet_name="Résumé", index=False)
        self._format_sheet(writer.sheets["Résumé"], summary)

    # ------------------------------------------------------------------
    # Formatage d'une feuille
    # ------------------------------------------------------------------

    @staticmethod
    def _format_sheet(ws, df: pd.DataFrame) -> None:
        # En-tête
        for col_idx, col_name in enumerate(df.columns, 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill      = _HEADER_FILL
            cell.font      = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border    = _BORDER

        # Lignes de données — couleurs alternées
        for row_idx in range(2, len(df) + 2):
            for col_idx in range(1, len(df.columns) + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.alignment = _LEFT
                cell.border    = _BORDER
                if row_idx % 2 == 0:
                    cell.fill = _ALT_FILL

        # Largeur automatique des colonnes
        for col_idx, col_name in enumerate(df.columns, 1):
            col_letter = get_column_letter(col_idx)
            values     = df.iloc[:, col_idx - 1].astype(str)
            max_len    = max(len(str(col_name)), values.str.len().max() if not values.empty else 0)
            ws.column_dimensions[col_letter].width = min(max_len + 4, 45)

        # Figer la première ligne
        ws.freeze_panes = ws["A2"]

        # Hauteur de la ligne d'en-tête
        ws.row_dimensions[1].height = 22
