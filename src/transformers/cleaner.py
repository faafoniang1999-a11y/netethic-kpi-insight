"""
src/transformers/cleaner.py
Classe DataCleaner — nettoyage et normalisation des données.
"""

import re
import logging
import pandas as pd
import numpy as np
from src.config import PLATFORM_MAPPING, UNKNOWN_PLATFORM, TIKTOK_PLATFORM

logger = logging.getLogger(__name__)


class DataCleaner:
    """
    Nettoie et normalise les DataFrames issus de MongoDB et PostgreSQL.
    """

    # ------------------------------------------------------------------
    # Nettoyage général
    # ------------------------------------------------------------------

    @staticmethod
    def remove_duplicates(
        df: pd.DataFrame,
        subset: list = None,
        keep: str = "first"
    ) -> pd.DataFrame:
        """Supprime les doublons."""
        before = len(df)
        df     = df.drop_duplicates(subset=subset, keep=keep)
        after  = len(df)
        print(f"  [Doublons] {before - after} supprimés ({after} restantes)")
        return df.reset_index(drop=True)

    @staticmethod
    def remove_nulls(
        df: pd.DataFrame,
        required_cols: list = None,
        threshold: float = 0.5
    ) -> pd.DataFrame:
        """Supprime les lignes avec trop de valeurs nulles."""
        before = len(df)

        if required_cols:
            df = df.dropna(subset=required_cols)

        max_nulls = int(len(df.columns) * threshold)
        df        = df[df.isnull().sum(axis=1) <= max_nulls]

        after = len(df)
        print(f"  [Nulls] {before - after} supprimées ({after} restantes)")
        return df.reset_index(drop=True)

    @staticmethod
    def fill_nulls(df: pd.DataFrame, fill_map: dict) -> pd.DataFrame:
        """Remplace les valeurs nulles selon un mapping colonne → valeur."""
        return df.fillna(fill_map)

    # ------------------------------------------------------------------
    # Normalisation des plateformes
    # ------------------------------------------------------------------

    @staticmethod
    def extract_platform(url: str) -> str:
        """Extrait la plateforme depuis une URL unique (utilisé dans les tests)."""
        if not isinstance(url, str) or not url.strip():
            return UNKNOWN_PLATFORM
        u = url.lower().strip()
        if not u.startswith("http"):
            return TIKTOK_PLATFORM
        for domain, platform_name in PLATFORM_MAPPING.items():
            if domain in u:
                return platform_name
        return UNKNOWN_PLATFORM

    @staticmethod
    def extract_platform_series(urls: pd.Series) -> pd.Series:
        """
        Extrait la plateforme depuis une Series d'URLs — opération vectorisée.
        Évite un .apply() ligne par ligne (O(N×M) → O(M) passes vectorisées).
        """
        s = urls.fillna("").astype(str).str.lower().str.strip()
        result = pd.Series(UNKNOWN_PLATFORM, index=urls.index, dtype=str)

        non_http = s.str.len().gt(0) & ~s.str.startswith("http")
        result[non_http] = TIKTOK_PLATFORM

        for domain, platform_name in PLATFORM_MAPPING.items():
            result[s.str.contains(domain, na=False, regex=False)] = platform_name

        return result

    # ------------------------------------------------------------------
    # Normalisation des dates
    # ------------------------------------------------------------------

    @staticmethod
    def parse_dates(df: pd.DataFrame, date_col: str) -> pd.DataFrame:
        """
        Convertit une colonne en datetime et extrait année, mois, semaine, jour.
        """
        df[date_col]       = pd.to_datetime(df[date_col], errors="coerce", utc=True)
        df[date_col]       = df[date_col].dt.tz_localize(None)
        df["mention_year"]  = df[date_col].dt.year
        df["mention_month"] = df[date_col].dt.month
        df["mention_week"]  = df[date_col].dt.isocalendar().week.astype(int)
        df["mention_date"]  = df[date_col].dt.normalize()
        return df

    # ------------------------------------------------------------------
    # Nettoyage du texte
    # ------------------------------------------------------------------

    @staticmethod
    def clean_text(text: str) -> str:
        """Nettoie le contenu textuel : URLs, mentions, espaces."""
        if not isinstance(text, str):
            return ""
        text = text.strip()
        text = re.sub(r"\s+",    " ",  text)
        text = re.sub(r"http\S+", "", text)
        text = re.sub(r"@\w+",   "",  text)
        text = re.sub(r"#(\w+)", r"\1", text)
        return text.strip()

    # ------------------------------------------------------------------
    # Conversion des types
    # ------------------------------------------------------------------

    @staticmethod
    def to_int(series: pd.Series) -> pd.Series:
        """Convertit une série en entier, remplace les invalides par 0."""
        return pd.to_numeric(series, errors="coerce").fillna(0).astype(int)

    # ------------------------------------------------------------------
    # Pipeline complet — profils
    # ------------------------------------------------------------------

    def clean_profiles(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Pipeline de nettoyage des profils MongoDB.
        1. Conversion profile_id
        2. Explosion school_id (liste → lignes)
        3. Conversion school_id en int
        4. Extraction plateforme depuis URL
        5. Conversion nb_followers
        6. Suppression doublons
        """
        try:
            print("--- Nettoyage des profils ---")
            print(f"  Lignes initiales : {len(df)}")

            df["profile_id"] = df["_id"].astype(str)
            df = df.explode("school_id")
            df["school_id"]  = pd.to_numeric(df["school_id"], errors="coerce")
            df = df.dropna(subset=["school_id"])
            df["school_id"]  = df["school_id"].astype(int)
            df["plateforme"] = self.extract_platform_series(df["url"])
            df["nb_abonnes"] = self.to_int(df["nb_followers"])
            df = df[df["plateforme"] != UNKNOWN_PLATFORM]
            df["type"] = df["type"].str.strip().str.lower().replace({
                "individual": "Individuel",
                "individuel":  "Individuel",
                "official":    "Officiel",
                "officiel":    "Officiel",
            })
            df = self.remove_duplicates(df)

            print(f"  Lignes finales   : {len(df)}")
            logger.info("Profils nettoyés : %d lignes", len(df))
            return df.reset_index(drop=True)
        except KeyError as e:
            logger.error("Nettoyage profils : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("Nettoyage profils : erreur inattendue — %s", e)
            raise

    # ------------------------------------------------------------------
    # Pipeline complet — publications
    # ------------------------------------------------------------------

    def clean_publications(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Pipeline de nettoyage des publications MongoDB.
        1. Conversion profile_id
        2. Conversion likes et commentaires
        3. Parsing des dates
        4. Extraction plateforme
        5. Suppression doublons et inconnus
        """
        try:
            print("--- Nettoyage des publications ---")
            print(f"  Lignes initiales : {len(df)}")

            df["profile_id"]      = df["profile_id"].astype(str)
            df["nb_likes"]        = self.to_int(df["likes"])
            df["nb_commentaires"] = self.to_int(df["number_of_comments"])
            df                    = self.parse_dates(df, "created_at")
            df["jour_collecte"]   = pd.to_datetime(df["created_at"], errors="coerce").dt.normalize()
            df["mois_collecte"]   = pd.to_datetime(df["created_at"], errors="coerce").dt.to_period("M")
            df["plateforme"]      = self.extract_platform_series(df["url"])
            df = df[df["plateforme"] != UNKNOWN_PLATFORM]
            df = self.remove_duplicates(df)

            print(f"  Lignes finales   : {len(df)}")
            logger.info("Publications nettoyées : %d lignes", len(df))
            return df.reset_index(drop=True)
        except KeyError as e:
            logger.error("Nettoyage publications : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("Nettoyage publications : erreur inattendue — %s", e)
            raise

    # ------------------------------------------------------------------
    # Pipeline complet — écoles
    # ------------------------------------------------------------------

    def clean_schools(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Pipeline de nettoyage du référentiel écoles PostgreSQL.
        1. Suppression doublons sur school_id
        2. Suppression nulls sur school_name
        3. Normalisation nom et ville
        4. Remplacement type_etablissement manquant
        """
        try:
            print("--- Nettoyage des écoles ---")
            print(f"  Lignes initiales : {len(df)}")

            df = self.remove_duplicates(df, subset=["school_id"])
            df = self.remove_nulls(df, required_cols=["school_name"])
            df["school_name"] = df["school_name"].str.strip()
            df["school_city"] = df["school_city"].str.strip().str.title()
            df["school_type"] = (
                df["school_type"]
                .fillna("Non renseigné")
                .astype(str)
                .str.strip()
                .replace({"0": "Non renseigné", "": "Non renseigné", "nan": "Non renseigné"})
            )

            print(f"  Lignes finales   : {len(df)}")
            logger.info("Écoles nettoyées : %d lignes", len(df))
            return df.reset_index(drop=True)
        except KeyError as e:
            logger.error("Nettoyage écoles : colonne manquante — %s", e)
            raise
        except Exception as e:
            logger.error("Nettoyage écoles : erreur inattendue — %s", e)
            raise
