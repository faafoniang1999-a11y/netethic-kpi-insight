"""
src/exporters/pdf_exporter.py
PdfExporter — export du rapport d'analyse au format PDF.
"""

import os
import logging
from datetime import datetime

from fpdf import FPDF, XPos, YPos

from src.config import PIPELINE_CONFIG

logger = logging.getLogger(__name__)

# ── Palette ───────────────────────────────────────────────────
_NAVY   = (13,  27,  42)
_BLUE   = (21,  101, 192)
_LIGHT  = (232, 240, 254)
_WHITE  = (255, 255, 255)
_GRAY   = (100, 112, 130)
_BLACK  = (30,  30,  30)

# ── Sanitisation latin-1 (police Helvetica) ───────────────────
_UNICODE_MAP = {
    "—": " - ", "–": " - ",
    "'": "'",   "'": "'",
    "’": "'",
    """: '"',   """: '"',
    "…": "...", "·": ".",
    "×": "x",   "•": "-",
    "é": "e",   "è": "e",  "ê": "e",  "ë": "e",
    "à": "a",   "â": "a",  "ä": "a",
    "î": "i",   "ï": "i",
    "ô": "o",   "ö": "o",
    "ù": "u",   "û": "u",  "ü": "u",
    "ç": "c",
    "É": "E",   "È": "E",  "Ê": "E",
    "À": "A",   "Â": "A",
    "Î": "I",   "Ô": "O",
    "Ù": "U",   "Û": "U",
    "Ç": "C",
    "%": "%",
}


def _c(text: str) -> str:
    """Sanitise un texte pour la police Helvetica (latin-1 uniquement)."""
    for char, rep in _UNICODE_MAP.items():
        text = text.replace(char, rep)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class PdfExporter(FPDF):
    """Genere un rapport d'analyse PDF a partir des KPIs calcules."""

    def __init__(self, export_dir: str = None):
        super().__init__()
        self.export_dir = export_dir or PIPELINE_CONFIG["export_dir"]
        self.set_margins(20, 20, 20)
        self.set_auto_page_break(auto=True, margin=20)

    # ------------------------------------------------------------------
    # Header / Footer
    # ------------------------------------------------------------------

    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*_NAVY)
        self.rect(0, 0, 210, 12, "F")
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*_WHITE)
        self.set_xy(10, 2)
        self.cell(0, 8, "Netethic KPI Insight - Axone Data", align="L")
        self.set_xy(0, 2)
        self.cell(200, 8, f"Page {self.page_no()}", align="R")
        self.set_text_color(*_BLACK)
        self.ln(10)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*_GRAY)
        date_str = datetime.now().strftime("%d/%m/%Y a %H:%M")
        self.cell(0, 6, _c(f"Genere le {date_str} - Axone Data"), align="C")

    # ------------------------------------------------------------------
    # Point d'entree public
    # ------------------------------------------------------------------

    def export(self, kpis: dict, filename: str = "rapport_analyse.pdf") -> str:
        os.makedirs(self.export_dir, exist_ok=True)
        path = os.path.join(self.export_dir, filename)

        try:
            self._page_title(kpis)
            self._page_stats(kpis)
            self._page_top_platforms(kpis)
            self._page_school_ranking(kpis)
            self._page_coverage(kpis)
            self._page_evolution(kpis)
            self._page_growth(kpis)
            self._page_recommendations(kpis)

            self.output(path)
            logger.info("PDF export : %s", path)
            print(f"  PDF  : {path}")
            return path

        except Exception as e:
            logger.error("PDF export failed : %s", e)
            raise

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------

    def _page_title(self, kpis: dict):
        # Calcul des chiffres dynamiques
        nb_ecoles      = 0
        nb_publications= 0
        nb_profils     = 0
        nb_plateformes = 0
        nb_kpis        = len(kpis)

        kpi2 = kpis.get("analytics_kpi2_messages")
        if kpi2 is not None and not kpi2.empty:
            if "nb_messages" in kpi2.columns:
                nb_publications = int(kpi2["nb_messages"].sum())
            nb_plateformes = len(kpi2)

        kpi7 = kpis.get("analytics_kpi7_classement_ecoles")
        if kpi7 is not None and not kpi7.empty:
            nb_ecoles = len(kpi7)

        kpi1 = kpis.get("analytics_kpi1_profils")
        if kpi1 is not None and not kpi1.empty:
            if "nb_profils" in kpi1.columns:
                nb_profils = int(kpi1["nb_profils"].sum())
            else:
                nb_profils = len(kpi1)

        self.add_page()
        self.set_fill_color(*_NAVY)
        self.rect(0, 0, 210, 80, "F")

        self.set_font("Helvetica", "B", 28)
        self.set_text_color(*_WHITE)
        self.set_xy(20, 22)
        self.cell(0, 12, "Netethic KPI Insight", align="L")

        self.set_font("Helvetica", "", 13)
        self.set_xy(20, 38)
        self.cell(0, 8, _c("Rapport d'analyse - Visibilite numerique des ecoles"), align="L")

        self.set_font("Helvetica", "", 10)
        self.set_text_color(100, 181, 246)
        self.set_xy(20, 52)
        self.cell(0, 7, _c(f"Axone Data - {datetime.now().strftime('%B %Y')}"), align="L")

        # Date d'execution du pipeline
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(*_WHITE)
        self.set_xy(20, 63)
        self.cell(0, 7, _c(f"Execute le {datetime.now().strftime('%d/%m/%Y a %H:%M')}"), align="L")

        self.set_text_color(*_BLACK)
        self.set_xy(20, 95)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, _c("Perimetre de l'analyse"))
        self.ln(10)

        items = [
            (f"{nb_ecoles}",              _c("etablissements scolaires analyses")),
            (f"{nb_publications:,}",      "publications collectees"),
            (f"{nb_profils:,}",           "comptes reseaux sociaux"),
            (f"{nb_plateformes}",         "plateformes couvertes"),
            (f"{nb_kpis}",                "indicateurs KPI calcules"),
        ]
        for value, label in items:
            self.set_x(20)
            self.set_font("Helvetica", "B", 14)
            self.set_text_color(*_BLUE)
            self.cell(30, 9, value)
            self.set_font("Helvetica", "", 10)
            self.set_text_color(*_BLACK)
            self.cell(0, 9, label)
            self.ln(9)

    def _page_stats(self, kpis: dict):
        self.add_page()
        self._section_title(_c("Chiffres cles du pipeline"))

        kpi2 = kpis.get("analytics_kpi2_messages")
        if kpi2 is not None and not kpi2.empty:
            total_pubs  = int(kpi2["nb_messages"].sum())    if "nb_messages"    in kpi2.columns else 0
            total_likes = int(kpi2["total_likes"].sum())    if "total_likes"    in kpi2.columns else 0
            total_coms  = int(kpi2["total_comments"].sum()) if "total_comments" in kpi2.columns else 0
            self._stat_row("Publications totales",  f"{total_pubs:,}")
            self._stat_row("Likes totaux",          f"{total_likes:,}")
            self._stat_row("Commentaires totaux",   f"{total_coms:,}")

        kpi1 = kpis.get("analytics_kpi1_profils")
        if kpi1 is not None and not kpi1.empty:
            self.ln(4)
            self._section_title(_c("Profils par ecole (extrait)"))
            cols = [c for c in ["nom_ecole", "nb_profils", "nb_plateformes_actives"] if c in kpi1.columns]
            hdrs = {"nom_ecole": _c("Ecole"), "nb_profils": "Profils", "nb_plateformes_actives": "Plateformes"}
            display = kpi1[cols].head(10)
            self._table(display, [hdrs[c] for c in cols], [80, 30, 40])

        kpi5 = kpis.get("analytics_kpi5_couverture")
        if kpi5 is not None and not kpi5.empty:
            self.ln(4)
            self._section_title(_c("Taux de couverture par plateforme"))
            self._table(
                kpi5[["plateforme", "nb_ecoles_presentes", "taux_couverture_pct"]],
                headers=["Plateforme", _c("Ecoles"), "Taux (%)"],
                col_widths=[70, 50, 50],
            )

    def _page_top_platforms(self, kpis: dict):
        kpi3 = kpis.get("analytics_kpi3_top_plateformes")
        if kpi3 is None or kpi3.empty:
            return
        self.add_page()
        self._section_title("Classement des plateformes - Score composite")
        cols    = ["rang", "plateforme", "nb_messages", "total_likes", "eng_par_msg", "score"]
        headers = ["Rang", "Plateforme", "Publications", "Likes", "Eng./pub.", "Score"]
        widths  = [20, 50, 35, 30, 30, 25]
        display = kpi3[[c for c in cols if c in kpi3.columns]]
        self._table(display, headers[:len(display.columns)], widths[:len(display.columns)])
        self.ln(6)
        self._note("Score = 50% volume + 30% engagement + 20% engagement/publication")

    def _page_school_ranking(self, kpis: dict):
        kpi7 = kpis.get("analytics_kpi7_classement_ecoles")
        if kpi7 is None or kpi7.empty:
            return
        self.add_page()
        self._section_title(_c("Classement des etablissements - Score de presence digitale"))
        cols    = ["nom_ecole", "ville", "nb_plateformes", "nb_abonnes", "nb_publications", "score_presence"]
        headers = [_c("Ecole"), "Ville", "Plateformes", _c("Abonnes"), "Publications", "Score"]
        widths  = [55, 30, 25, 25, 30, 25]
        display = kpi7[[c for c in cols if c in kpi7.columns]].head(15)
        self._table(display, headers, widths)

    def _page_coverage(self, kpis: dict):
        kpi5 = kpis.get("analytics_kpi5_couverture")
        if kpi5 is None or kpi5.empty:
            return
        self.add_page()
        self._section_title(_c("Presence des ecoles par plateforme"))
        cols    = [c for c in ["plateforme", "nb_ecoles_presentes", "nb_ecoles_absentes", "taux_couverture_pct"] if c in kpi5.columns]
        hdrs    = {"plateforme": "Plateforme", "nb_ecoles_presentes": _c("Presentes"),
                   "nb_ecoles_absentes": _c("Absentes"), "taux_couverture_pct": "Taux (%)"}
        widths  = [60, 35, 35, 40]
        display = kpi5[cols]
        self._table(display, [hdrs[c] for c in cols], widths[:len(cols)])

    def _page_evolution(self, kpis: dict):
        kpi4 = kpis.get("analytics_kpi4_evolution")
        if kpi4 is None or kpi4.empty:
            return
        self.add_page()
        self._section_title(_c("Evolution mensuelle des publications"))
        self._note(_c("Volume de publications par plateforme et par periode (30 dernieres lignes)"))

        cols   = [c for c in ["periode", "plateforme", "nb_messages"] if c in kpi4.columns]
        hdrs   = {"periode": _c("Periode"), "plateforme": "Plateforme", "nb_messages": "Publications"}
        widths = [55, 65, 50]
        display = kpi4[cols].head(30)
        self._table(display, [hdrs[c] for c in cols], widths[:len(cols)])

    def _page_growth(self, kpis: dict):
        kpi6 = kpis.get("analytics_kpi6_croissance")
        if kpi6 is None or kpi6.empty:
            return
        self.add_page()
        self._section_title(_c("Croissance mensuelle par ecole"))
        self._note(_c("Taux de croissance = variation du nombre de publications entre deux periodes consecutives"))

        cols  = [c for c in ["nom_ecole", "plateforme", "periode", "nb_messages", "taux_croissance_pct"] if c in kpi6.columns]
        hdrs  = {
            "nom_ecole":          _c("Ecole"),
            "plateforme":         "Plateforme",
            "periode":            _c("Periode"),
            "nb_messages":        "Publications",
            "taux_croissance_pct":"Croissance (%)",
        }
        widths = [50, 40, 30, 30, 40]
        display = kpi6[cols].head(25)
        self._table(display, [hdrs[c] for c in cols], widths[:len(cols)])

    def _page_recommendations(self, kpis: dict):
        self.add_page()
        self._section_title("Recommandations prioritaires")

        # Calcul dynamique
        kpi3 = kpis.get("analytics_kpi3_top_plateformes")
        best_platform = "Instagram"
        if kpi3 is not None and not kpi3.empty and "plateforme" in kpi3.columns:
            best_platform = str(kpi3.iloc[0]["plateforme"])

        kpi5 = kpis.get("analytics_kpi5_couverture")
        nb_absents = 0
        if kpi5 is not None and not kpi5.empty and "nb_ecoles_absentes" in kpi5.columns:
            nb_absents = int(kpi5["nb_ecoles_absentes"].max())

        recs = [
            ("1", _c(f"Priorite : {best_platform}"),
             _c(f"{best_platform} est la plateforme n1 du classement composite. Toutes les ecoles doivent y etre presentes.")),
            ("2", _c("Creer des comptes pour les ecoles absentes"),
             _c(f"Jusqu'a {nb_absents} etablissements absents sur certaines plateformes. Creation de comptes officiels recommandee.")),
            ("3", _c("Mettre en place un calendrier editorial"),
             _c("L'activite presente des pics et des chutes. Une regularite de publication est indispensable.")),
            ("4", "Developper YouTube et TikTok",
             _c("Fort potentiel pedagogique de YouTube. TikTok touche une audience jeune sous-exploitee.")),
            ("5", _c("Reduire l'effort sur les plateformes a faible ROI"),
             _c("Reorienter les efforts des plateformes avec peu d'engagement vers celles au score composite eleve.")),
        ]

        for num, title, detail in recs:
            self.set_fill_color(*_LIGHT)
            self.set_x(20)
            self.rect(20, self.get_y(), 170, 18, "F")

            self.set_xy(23, self.get_y() + 2)
            self.set_font("Helvetica", "B", 11)
            self.set_text_color(*_BLUE)
            self.cell(8, 6, num + ".")
            self.set_font("Helvetica", "B", 10)
            self.set_text_color(*_NAVY)
            self.cell(0, 6, title)
            self.ln(7)

            self.set_x(31)
            self.set_font("Helvetica", "", 9)
            self.set_text_color(*_GRAY)
            self.multi_cell(159, 5, detail)
            self.ln(3)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _section_title(self, text: str):
        self.set_fill_color(*_NAVY)
        self.set_text_color(*_WHITE)
        self.set_font("Helvetica", "B", 12)
        self.set_x(20)
        self.cell(170, 9, f"  {text}", fill=True,
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(5)
        self.set_text_color(*_BLACK)

    def _stat_row(self, label: str, value: str):
        self.set_x(20)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*_GRAY)
        self.cell(100, 8, _c(label))
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(*_NAVY)
        self.cell(0, 8, _c(value))
        self.ln(8)
        self.set_text_color(*_BLACK)

    def _table(self, df, headers: list, col_widths: list = None):
        if col_widths is None:
            col_widths = [int(170 / len(headers))] * len(headers)

        self.set_fill_color(*_NAVY)
        self.set_text_color(*_WHITE)
        self.set_font("Helvetica", "B", 9)
        self.set_x(20)
        for header, width in zip(headers, col_widths):
            self.cell(width, 8, _c(str(header)), border=0, fill=True, align="C")
        self.ln()

        self.set_font("Helvetica", "", 9)
        for i, (_, row) in enumerate(df.iterrows()):
            self.set_x(20)
            fill = i % 2 == 0
            self.set_fill_color(*_LIGHT)
            self.set_text_color(*_BLACK)
            for val, width in zip(row.values, col_widths):
                if isinstance(val, float):
                    text = f"{val:.2f}"
                else:
                    text = str(val)
                self.cell(width, 7, _c(text[:25]), border=0, fill=fill, align="L")
            self.ln()
        self.ln(3)

    def _note(self, text: str):
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*_GRAY)
        self.set_x(20)
        self.cell(0, 6, _c(text))
        self.ln(6)
        self.set_text_color(*_BLACK)
