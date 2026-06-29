"""
src/analytics/kpi_calculator.py
Classe KPICalculator — calcul de tous les KPIs de visibilité des écoles.
"""

import logging
import pandas as pd
import numpy as np
from src.config import (
    SCORE_WEIGHT_PROFILS, SCORE_WEIGHT_PLATEFORMES,
    SCORE_WEIGHT_ABONNES, SCORE_WEIGHT_PUBLICATIONS, SCORE_WEIGHT_LIKES,
    SCORE_WEIGHT_VOLUME, SCORE_WEIGHT_ENGAGEMENT, SCORE_WEIGHT_ENG_PER_MSG,
    PIPELINE_CONFIG,
)

logger = logging.getLogger(__name__)


class KPICalculator:
    """
    Calcule les 8 KPIs de visibilité des établissements scolaires.
    """

    # ------------------------------------------------------------------
    # Utilitaires
    # ------------------------------------------------------------------

    @staticmethod
    def normalize(series: pd.Series) -> pd.Series:
        """Normalise une série entre 0 et 1 (min-max scaling)."""
        min_v = series.min()
        max_v = series.max()
        if max_v == min_v:
            return pd.Series([0.5] * len(series), index=series.index)
        return (series - min_v) / (max_v - min_v + 1e-9)

    # ------------------------------------------------------------------
    # KPI 1 — Profils par école et plateforme
    # ------------------------------------------------------------------

    def compute_kpi1_profils(
        self,
        df_profiles: pd.DataFrame,
        df_schools: pd.DataFrame
    ) -> pd.DataFrame:
        """
        KPI 1 : Nombre de profils actifs par école et plateforme.
        """
        try:
            merged = df_profiles.merge(
                df_schools[["school_id", "school_name", "school_city"]],
                on="school_id", how="left"
            )
            result = (
                merged.groupby(["school_name", "school_city", "plateforme"])
                .size()
                .reset_index(name="nb_profils")
                .dropna(subset=["school_name"])
                .drop_duplicates()
                .sort_values("nb_profils", ascending=False)
            )
            return result
        except KeyError as e:
            logger.error("KPI1 : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("KPI1 : erreur calcul profils — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 1b — Types de profils
    # ------------------------------------------------------------------

    @staticmethod
    def compute_kpi1b_types(df_profiles: pd.DataFrame) -> pd.DataFrame:
        """
        KPI 1b : Répartition des profils par type (officiel / non officiel).
        """
        try:
            result = df_profiles["type"].value_counts().reset_index()
            result.columns = ["type_profil", "nb_profils"]
            result["pct"] = (result["nb_profils"] / result["nb_profils"].sum() * 100).round(1)
            return result
        except KeyError as e:
            logger.error("KPI1b : colonne manquante — %s", e)
            raise
        except ZeroDivisionError:
            logger.error("KPI1b : aucun profil — division par zéro")
            raise
        except Exception as e:
            logger.error("KPI1b : erreur calcul types — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 2 — Volume de messages par plateforme
    # ------------------------------------------------------------------

    @staticmethod
    def compute_kpi2_messages(df_pubs_enriched: pd.DataFrame) -> pd.DataFrame:
        """
        KPI 2 : Volume total de publications par plateforme.
        """
        try:
            result = (
                df_pubs_enriched.groupby("plateforme")
                .agg(
                    nb_messages=("plateforme", "count"),
                    total_likes=("nb_likes", "sum"),
                    total_comments=("nb_commentaires", "sum")
                )
                .reset_index()
                .sort_values("nb_messages", ascending=False)
            )
            return result
        except KeyError as e:
            logger.error("KPI2 : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("KPI2 : erreur calcul messages — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 3 — Top plateformes par score
    # ------------------------------------------------------------------

    def compute_kpi3_top_plateformes(
        self,
        df_kpi2: pd.DataFrame,
        top_n: int = None
    ) -> pd.DataFrame:
        """
        KPI 3 : Classement des plateformes par score composite.
        Score = 50% volume + 30% engagement + 20% engagement/message
        """
        try:
            if top_n is None:
                top_n = PIPELINE_CONFIG["top_plateformes"]
            df = df_kpi2.copy()
            df["engagement"]   = df["total_likes"] + df["total_comments"]
            df["eng_par_msg"]  = (df["engagement"] / df["nb_messages"]).round(1)
            df["score"] = (
                SCORE_WEIGHT_VOLUME      * self.normalize(df["nb_messages"])
                + SCORE_WEIGHT_ENGAGEMENT  * self.normalize(df["engagement"])
                + SCORE_WEIGHT_ENG_PER_MSG * self.normalize(df["eng_par_msg"])
            ).round(3)

            df = df.sort_values("score", ascending=False).head(top_n).reset_index(drop=True)
            df.index += 1
            df = df.reset_index().rename(columns={"index": "rang"})
            return df
        except KeyError as e:
            logger.error("KPI3 : colonne manquante — %s", e)
            raise
        except ZeroDivisionError:
            logger.error("KPI3 : division par zéro lors du calcul engagement/message")
            raise
        except Exception as e:
            logger.error("KPI3 : erreur calcul top plateformes — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 4 — Évolution quotidienne
    # ------------------------------------------------------------------

    @staticmethod
    def compute_kpi4_evolution(df_pubs_enriched: pd.DataFrame) -> pd.DataFrame:
        """
        KPI 4 : Évolution quotidienne des publications par plateforme et école.
        """
        try:
            result = (
                df_pubs_enriched.groupby(["jour_collecte", "plateforme", "school_name"])
                .size()
                .reset_index(name="nb_messages")
                .rename(columns={
                    "jour_collecte": "date_collecte",
                    "school_name":   "nom_ecole"
                })
                .dropna(subset=["nom_ecole"])
                .drop_duplicates()
                .sort_values(["date_collecte", "plateforme"])
            )
            return result
        except KeyError as e:
            logger.error("KPI4 : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("KPI4 : erreur calcul évolution — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 5 — Taux de couverture par plateforme
    # ------------------------------------------------------------------

    @staticmethod
    def compute_kpi5_couverture(
        df_profiles: pd.DataFrame,
        total_schools: int
    ) -> pd.DataFrame:
        """
        KPI 5 : Pourcentage d'écoles présentes sur chaque plateforme.
        """
        try:
            if total_schools == 0:
                raise ValueError("total_schools est égal à 0 — impossible de calculer le taux de couverture")

            result = (
                df_profiles.groupby("plateforme")["school_id"]
                .nunique()
                .reset_index(name="nb_ecoles_presentes")
                .sort_values("nb_ecoles_presentes", ascending=False)
            )
            result["taux_couverture_pct"] = (
                result["nb_ecoles_presentes"] / total_schools * 100
            ).round(1)
            return result
        except KeyError as e:
            logger.error("KPI5 : colonne manquante — %s", e)
            raise
        except ValueError as e:
            logger.error("KPI5 : %s", e)
            raise
        except Exception as e:
            logger.error("KPI5 : erreur calcul couverture — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 6 — Croissance mensuelle
    # ------------------------------------------------------------------

    @staticmethod
    def compute_kpi6_croissance(df_pubs_enriched: pd.DataFrame) -> pd.DataFrame:
        """
        KPI 6 : Taux de croissance mensuel des publications.
        """
        try:
            result = (
                df_pubs_enriched.groupby("mois_collecte")
                .size()
                .reset_index(name="nb_messages")
                .sort_values("mois_collecte")
            )
            result["mois"] = result["mois_collecte"].astype(str)
            result["taux_croissance_pct"] = (
                result["nb_messages"].pct_change().mul(100).round(1)
            )
            result = result[result["nb_messages"] >= PIPELINE_CONFIG["kpi6_min_publications"]]
            clip = PIPELINE_CONFIG["kpi6_growth_clip"]
            result["taux_croissance_pct"] = result["taux_croissance_pct"].clip(-clip, clip)
            result = result.drop(columns=["mois_collecte"])
            return result
        except KeyError as e:
            logger.error("KPI6 : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("KPI6 : erreur calcul croissance — %s", e)
            raise

    # ------------------------------------------------------------------
    # KPI 7 — Classement des écoles
    # ------------------------------------------------------------------

    def compute_kpi7_classement(
        self,
        df_schools: pd.DataFrame,
        df_profiles: pd.DataFrame,
        df_pubs_enriched: pd.DataFrame
    ) -> pd.DataFrame:
        """
        KPI 7 : Score composite de présence digitale par école.
        Score = 25% profils + 20% plateformes + 20% abonnés
               + 20% publications + 15% likes
        """
        try:
            # Agrégation profils
            df_prof_agg = df_profiles.groupby("school_id").agg(
                nb_profils=("plateforme", "count"),
                nb_plateformes=("plateforme", "nunique"),
                nb_abonnes=("nb_abonnes", "sum")
            ).reset_index()

            # Agrégation publications
            df_pub_agg = df_pubs_enriched.dropna(subset=["school_id"]).groupby("school_id").agg(
                nb_publications=("plateforme", "count"),
                total_likes=("nb_likes", "sum"),
                total_comments=("nb_commentaires", "sum")
            ).reset_index()

            # Jointure
            result = (
                df_schools[["school_id", "school_name", "school_city", "school_type"]]
                .rename(columns={
                    "school_name": "nom_ecole",
                    "school_city": "ville",
                    "school_type": "type_etablissement"
                })
                .merge(df_prof_agg, on="school_id", how="left")
                .merge(df_pub_agg,  on="school_id", how="left")
                .fillna(0)
                .drop_duplicates(subset=["nom_ecole"])
            )

            # Calcul du score
            result["score_presence"] = (
                SCORE_WEIGHT_PROFILS      * self.normalize(result["nb_profils"])
                + SCORE_WEIGHT_PLATEFORMES  * self.normalize(result["nb_plateformes"])
                + SCORE_WEIGHT_ABONNES      * self.normalize(result["nb_abonnes"])
                + SCORE_WEIGHT_PUBLICATIONS * self.normalize(result["nb_publications"])
                + SCORE_WEIGHT_LIKES        * self.normalize(result["total_likes"])
            ).round(3)

            result = result.sort_values("score_presence", ascending=False).reset_index(drop=True)
            return result
        except KeyError as e:
            logger.error("KPI7 : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("KPI7 : erreur calcul classement écoles — %s", e)
            raise

    # ------------------------------------------------------------------
    # Pipeline complet — tous les KPIs
    # ------------------------------------------------------------------

    def compute_all(
        self,
        df_schools: pd.DataFrame,
        df_profiles: pd.DataFrame,
        df_pubs_enriched: pd.DataFrame
    ) -> dict:
        """
        Calcule tous les KPIs et retourne un dictionnaire
        {nom_table: DataFrame}.
        """
        try:
            print("--- Calcul des KPIs ---")

            total_schools = len(df_schools)
            kpi2          = self.compute_kpi2_messages(df_pubs_enriched)

            kpis = {
                "analytics_kpi1_profils":           self.compute_kpi1_profils(df_profiles, df_schools),
                "analytics_kpi1b_types_profils":    self.compute_kpi1b_types(df_profiles),
                "analytics_kpi2_messages":          kpi2,
                "analytics_kpi3_top_plateformes":   self.compute_kpi3_top_plateformes(kpi2),
                "analytics_kpi4_evolution":         self.compute_kpi4_evolution(df_pubs_enriched),
                "analytics_kpi5_couverture":        self.compute_kpi5_couverture(df_profiles, total_schools),
                "analytics_kpi6_croissance":        self.compute_kpi6_croissance(df_pubs_enriched),
                "analytics_kpi7_classement_ecoles": self.compute_kpi7_classement(df_schools, df_profiles, df_pubs_enriched),
            }

            for name, df in kpis.items():
                print(f"  ✓ {name} : {len(df):,} lignes")

            print("--- KPIs calculés ---")
            logger.info("Tous les KPIs calculés avec succès")
            return kpis
        except Exception as e:
            logger.error("KPIs : erreur lors du calcul global — %s", e)
            raise
