"""
src/transformers/mapper.py
Classe SchoolMapper — jointure entre profils MongoDB et écoles PostgreSQL.
"""

import logging
import pandas as pd
from src.config import UNKNOWN_PLATFORM

logger = logging.getLogger(__name__)


class SchoolMapper:
    """
    Fait le lien entre les données MongoDB (profils, publications)
    et le référentiel des écoles PostgreSQL.
    """

    # ------------------------------------------------------------------
    # Jointure profils ↔ écoles
    # ------------------------------------------------------------------

    @staticmethod
    def filter_profiles_by_schools(
        df_profiles: pd.DataFrame,
        df_schools: pd.DataFrame,
        profile_school_col: str = "school_id",
        school_id_col: str = "school_id"
    ) -> pd.DataFrame:
        """
        Filtre les profils pour ne garder que ceux
        appartenant à une école connue dans le référentiel.
        """
        try:
            valid_ids = set(df_schools[school_id_col].tolist())
            filtered  = df_profiles[df_profiles[profile_school_col].isin(valid_ids)]
            print(f"  [Mapper] Profils filtrés : {len(filtered)} / {len(df_profiles)}")
            return filtered.reset_index(drop=True)
        except KeyError as e:
            logger.error("Mapper : colonne manquante lors du filtre profils — %s", e)
            raise
        except Exception as e:
            logger.error("Mapper : erreur filtre profils — %s", e)
            raise

    @staticmethod
    def join_profiles_schools(
        df_profiles: pd.DataFrame,
        df_schools: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Enrichit les profils avec les informations de l'école.
        Jointure sur school_id.
        """
        try:
            school_info = df_schools[["school_id", "school_name", "school_city", "school_type"]]
            merged = df_profiles.merge(school_info, on="school_id", how="left")
            return merged
        except KeyError as e:
            logger.error("Mapper : colonne manquante jointure profils-écoles — %s", e)
            raise
        except Exception as e:
            logger.error("Mapper : erreur jointure profils-écoles — %s", e)
            raise

    # ------------------------------------------------------------------
    # Jointure publications ↔ profils ↔ écoles
    # ------------------------------------------------------------------

    @staticmethod
    def join_publications_profiles(
        df_pubs: pd.DataFrame,
        df_profiles: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Enrichit les publications avec les informations du profil.
        Jointure sur profile_id.
        """
        try:
            profile_info = df_profiles.drop_duplicates(subset=["profile_id"])[
                ["profile_id", "school_id", "type", "nb_abonnes"]
            ]
            merged = df_pubs.merge(profile_info, on="profile_id", how="left")
            return merged
        except KeyError as e:
            logger.error("Mapper : colonne manquante jointure publications-profils — %s", e)
            raise
        except Exception as e:
            logger.error("Mapper : erreur jointure publications-profils — %s", e)
            raise

    @staticmethod
    def join_publications_schools(
        df_pubs: pd.DataFrame,
        df_schools: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Enrichit les publications avec les informations de l'école.
        Jointure sur school_id.
        """
        try:
            school_info = df_schools[["school_id", "school_name", "school_city"]]
            merged = df_pubs.merge(school_info, on="school_id", how="left")
            return merged
        except KeyError as e:
            logger.error("Mapper : colonne manquante jointure publications-écoles — %s", e)
            raise
        except Exception as e:
            logger.error("Mapper : erreur jointure publications-écoles — %s", e)
            raise

    # ------------------------------------------------------------------
    # Pipeline complet
    # ------------------------------------------------------------------

    def build_enriched_publications(
        self,
        df_pubs: pd.DataFrame,
        df_profiles: pd.DataFrame,
        df_schools: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Construit le dataset enrichi final :
        publications + profils + écoles.
        """
        try:
            print("--- Construction du dataset enrichi ---")

            # 1. Filtrer les profils par écoles connues
            df_profiles = self.filter_profiles_by_schools(df_profiles, df_schools)

            # 2. Jointure publications ↔ profils
            df_enriched = self.join_publications_profiles(df_pubs, df_profiles)

            # 3. Jointure ↔ écoles
            df_enriched = self.join_publications_schools(df_enriched, df_schools)

            # 4. Suppression des publications sans école
            df_enriched = df_enriched.dropna(subset=["school_id"]).drop_duplicates()

            print(f"  Dataset enrichi : {len(df_enriched):,} lignes")
            logger.info("Dataset enrichi construit : %d lignes", len(df_enriched))
            return df_enriched.reset_index(drop=True)
        except Exception as e:
            logger.error("Mapper : erreur construction dataset enrichi — %s", e)
            raise
