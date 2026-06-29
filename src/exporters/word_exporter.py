"""
src/exporters/word_exporter.py
WordExporter — export du rapport d'analyse au format Word (.docx).
"""

import os
import logging
from datetime import datetime

from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from src.config import PIPELINE_CONFIG

logger = logging.getLogger(__name__)

# ── Couleurs ──────────────────────────────────────────────────
_NAVY  = RGBColor(13,  27,  42)
_BLUE  = RGBColor(21,  101, 192)
_GRAY  = RGBColor(100, 112, 130)
_WHITE = RGBColor(255, 255, 255)


def _hex(r: int, g: int, b: int) -> str:
    return f"{r:02X}{g:02X}{b:02X}"


def _set_cell_bg(cell, hex_color: str):
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"),  "clear")
    tcPr.append(shd)


class WordExporter:
    """Génère un rapport d'analyse Word à partir des KPIs calculés."""

    def __init__(self, export_dir: str = None):
        self.export_dir = export_dir or PIPELINE_CONFIG["export_dir"]
        self.doc = Document()
        self._setup_styles()

    # ------------------------------------------------------------------
    # Point d'entrée public
    # ------------------------------------------------------------------

    def export(self, kpis: dict, filename: str = "rapport_analyse.docx") -> str:
        os.makedirs(self.export_dir, exist_ok=True)
        path = os.path.join(self.export_dir, filename)

        try:
            self._title_page()
            self._stats_section(kpis)
            self._top_platforms_section(kpis)
            self._school_ranking_section(kpis)
            self._coverage_section(kpis)
            self._recommendations_section()

            self.doc.save(path)
            logger.info("Word export : %s", path)
            print(f"  Word : {path}")
            return path

        except Exception as e:
            logger.error("Word export failed : %s", e)
            raise

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------

    def _setup_styles(self):
        section = self.doc.sections[0]
        section.page_width  = Cm(21)
        section.page_height = Cm(29.7)
        section.left_margin = section.right_margin = Cm(2.5)
        section.top_margin  = section.bottom_margin = Cm(2)

    # ------------------------------------------------------------------
    # Pages / sections
    # ------------------------------------------------------------------

    def _title_page(self):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(60)

        run = p.add_run("Netethic KPI Insight")
        run.font.size  = Pt(28)
        run.font.bold  = True
        run.font.color.rgb = _NAVY

        self.doc.add_paragraph()
        sub = self.doc.add_paragraph()
        run2 = sub.add_run("Rapport d'analyse — Visibilité numérique des établissements scolaires")
        run2.font.size  = Pt(14)
        run2.font.color.rgb = _BLUE

        self.doc.add_paragraph()
        meta = self.doc.add_paragraph()
        run3 = meta.add_run(f"Axone Data  ·  {datetime.now().strftime('%B %Y')}  ·  24 écoles  ·  51 802 publications")
        run3.font.size  = Pt(10)
        run3.font.color.rgb = _GRAY
        run3.font.italic = True

        self.doc.add_page_break()

    def _stats_section(self, kpis: dict):
        self._heading("Chiffres clés")

        kpi2 = kpis.get("analytics_kpi2_messages")
        if kpi2 is not None and not kpi2.empty:
            stats = [
                ("Publications totales",   f"{int(kpi2['nb_messages'].sum()):,}"),
                ("Likes totaux",           f"{int(kpi2['total_likes'].sum()):,}"),
                ("Commentaires totaux",    f"{int(kpi2['total_comments'].sum()):,}"),
                ("Établissements",         "24"),
                ("Plateformes couvertes",  str(len(kpi2))),
                ("Tables KPI générées",   str(len(kpis))),
            ]
            tbl = self.doc.add_table(rows=1, cols=2)
            tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
            tbl.style     = "Table Grid"

            hdr = tbl.rows[0].cells
            for cell, text in zip(hdr, ["Indicateur", "Valeur"]):
                cell.text = text
                _set_cell_bg(cell, _hex(13, 27, 42))
                cell.paragraphs[0].runs[0].font.color.rgb = _WHITE
                cell.paragraphs[0].runs[0].font.bold      = True

            for label, value in stats:
                row = tbl.add_row().cells
                row[0].text = label
                row[1].text = value
                row[1].paragraphs[0].runs[0].font.bold = True
                row[1].paragraphs[0].runs[0].font.color.rgb = _BLUE

            tbl.columns[0].width = Cm(10)
            tbl.columns[1].width = Cm(5)
            self.doc.add_paragraph()

    def _top_platforms_section(self, kpis: dict):
        kpi3 = kpis.get("analytics_kpi3_top_plateformes")
        if kpi3 is None or kpi3.empty:
            return

        self._heading("Classement des plateformes — Score composite")
        self._note("Score = 50% volume + 30% engagement + 20% engagement/publication")

        cols    = ["rang", "plateforme", "nb_messages", "total_likes", "eng_par_msg", "score"]
        headers = ["Rang", "Plateforme", "Publications", "Likes", "Eng./pub.", "Score"]
        display = kpi3[[c for c in cols if c in kpi3.columns]]
        self._df_to_table(display, headers[:len(display.columns)])
        self.doc.add_paragraph()

    def _school_ranking_section(self, kpis: dict):
        kpi7 = kpis.get("analytics_kpi7_classement_ecoles")
        if kpi7 is None or kpi7.empty:
            return

        self._heading("Classement des établissements — Score de présence digitale")
        cols    = ["nom_ecole", "ville", "nb_plateformes", "nb_abonnes", "nb_publications", "score_presence"]
        headers = ["École", "Ville", "Plateformes", "Abonnés", "Publications", "Score"]
        display = kpi7[[c for c in cols if c in kpi7.columns]].head(15)
        self._df_to_table(display, headers)
        self.doc.add_paragraph()

    def _coverage_section(self, kpis: dict):
        kpi5 = kpis.get("analytics_kpi5_couverture")
        if kpi5 is None or kpi5.empty:
            return

        self._heading("Taux de couverture par plateforme")
        cols    = ["plateforme", "nb_ecoles_presentes", "taux_couverture_pct"]
        headers = ["Plateforme", "Écoles présentes", "Taux (%)"]
        display = kpi5[[c for c in cols if c in kpi5.columns]]
        self._df_to_table(display, headers)
        self.doc.add_paragraph()

    def _recommendations_section(self):
        self._heading("Recommandations prioritaires")

        recs = [
            ("1. Créer des comptes officiels Instagram",
             "5 établissements sont totalement absents des réseaux sociaux (Saint-Gaudens ×3, Ariana, Barcelone). La création d'un compte Instagram officiel est la première action à mener."),
            ("2. Renforcer la stratégie Instagram",
             "Score composite 0.93/1 avec 566 likes/publication en moyenne — 6× plus qu'Facebook. Instagram doit être la priorité de communication pour toutes les écoles."),
            ("3. Mettre en place un calendrier éditorial",
             "L'activité chute de 49% en février après le pic de janvier (+77.7%). Une publication régulière tout au long de l'année est nécessaire."),
            ("4. Développer YouTube et TikTok",
             "8 écoles absentes de YouTube malgré son fort potentiel pédagogique. TikTok touche une audience jeune mais reste sous-utilisé (9 écoles, 37.5%)."),
            ("5. Réduire l'effort sur Twitter/X",
             "15 363 publications mais seulement 90 likes/publication. Le ROI est 6× inférieur à Instagram. Réorienter cet effort vers Instagram et Facebook."),
        ]

        for title, detail in recs:
            p_title = self.doc.add_paragraph()
            run = p_title.add_run(title)
            run.font.bold      = True
            run.font.color.rgb = _NAVY
            run.font.size      = Pt(11)

            p_detail = self.doc.add_paragraph()
            p_detail.paragraph_format.left_indent = Cm(0.5)
            run2 = p_detail.add_run(detail)
            run2.font.color.rgb = _GRAY
            run2.font.size      = Pt(10)
            self.doc.add_paragraph()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _heading(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after  = Pt(4)
        run = p.add_run(text)
        run.font.size      = Pt(13)
        run.font.bold      = True
        run.font.color.rgb = _NAVY

    def _note(self, text: str):
        p = self.doc.add_paragraph()
        run = p.add_run(text)
        run.font.size      = Pt(9)
        run.font.italic    = True
        run.font.color.rgb = _GRAY

    def _df_to_table(self, df, headers: list):
        tbl = self.doc.add_table(rows=1, cols=len(headers))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.LEFT

        # En-tête
        for cell, h in zip(tbl.rows[0].cells, headers):
            cell.text = h
            _set_cell_bg(cell, _hex(13, 27, 42))
            run = cell.paragraphs[0].runs[0]
            run.font.color.rgb = _WHITE
            run.font.bold      = True
            run.font.size      = Pt(9)

        # Données
        for i, (_, row) in enumerate(df.iterrows()):
            cells = tbl.add_row().cells
            if i % 2 == 0:
                for cell in cells:
                    _set_cell_bg(cell, "EEF3FD")
            for cell, val in zip(cells, row.values):
                text = str(val) if not isinstance(val, float) else f"{val:.2f}"
                cell.text = text
                cell.paragraphs[0].runs[0].font.size = Pt(9)
