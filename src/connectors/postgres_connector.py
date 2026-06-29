"""
src/connectors/postgres_connector.py
Classe PostgresConnector — gestion de la connexion et des requêtes PostgreSQL.
"""

import pandas as pd
from sqlalchemy import create_engine, text
from src.config import PG_URL, PG_DATABASE, PG_TIMEOUT


class PostgresConnector:
    """
    Gère la connexion et les opérations sur la base PostgreSQL.
    """

    def __init__(self, url: str = PG_URL):
        self._url    = url
        self._engine = None

    # ------------------------------------------------------------------
    # Connexion
    # ------------------------------------------------------------------

    def connect(self):
        """Initialise le moteur SQLAlchemy."""
        self._engine = create_engine(
            self._url, connect_args={"connect_timeout": PG_TIMEOUT}
        )
        return self

    def test_connection(self) -> str:
        """Teste la connexion et retourne la version PostgreSQL."""
        with self._engine.connect() as conn:
            version = conn.execute(text("SELECT version()")).fetchone()[0]
        return version

    @property
    def engine(self):
        if self._engine is None:
            self.connect()
        return self._engine

    # ------------------------------------------------------------------
    # Lecture
    # ------------------------------------------------------------------

    def list_tables(self) -> pd.DataFrame:
        """Retourne la liste de toutes les tables du schéma public."""
        query = """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """
        return pd.read_sql(query, self.engine)

    def get_table_stats(self, table_name: str) -> dict:
        """Retourne les statistiques de base d'une table."""
        row_count = pd.read_sql(
            f'SELECT COUNT(*) AS total FROM "{table_name}";',
            self.engine
        ).iloc[0]["total"]

        columns = pd.read_sql(
            f"""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = '{table_name}'
            ORDER BY ordinal_position;
            """,
            self.engine
        )

        return {
            "table_name":  table_name,
            "row_count":   row_count,
            "columns":     columns,
        }

    def read_table(self, table_name: str, limit: int = None) -> pd.DataFrame:
        """Charge une table complète ou avec limite en DataFrame."""
        query = f'SELECT * FROM "{table_name}"'
        if limit:
            query += f" LIMIT {limit}"
        return pd.read_sql(query, self.engine)

    def read_query(self, query: str) -> pd.DataFrame:
        """Exécute une requête SQL et retourne un DataFrame."""
        return pd.read_sql(query, self.engine)

    def read_schools(self) -> pd.DataFrame:
        """Charge le référentiel des établissements scolaires."""
        query = """
            SELECT
                id       AS school_id,
                name     AS school_name,
                city     AS school_city,
                category AS school_type,
                website  AS school_website,
                phone    AS school_phone,
                latitude,
                longitude
            FROM schools_school
            ORDER BY name;
        """
        return pd.read_sql(query, self.engine)

    # ------------------------------------------------------------------
    # Écriture
    # ------------------------------------------------------------------

    def write_table(
        self,
        df: pd.DataFrame,
        table_name: str,
        if_exists: str = "replace",
        schema: str = "public"
    ) -> int:
        """
        Écrit un DataFrame dans PostgreSQL.
        Retourne le nombre de lignes écrites.
        """
        df = self._clean_for_sql(df)
        with self.engine.begin() as conn:
            df.to_sql(
                table_name,
                conn,
                if_exists=if_exists,
                index=False,
                schema=schema
            )
        return len(df)

    def execute(self, query: str) -> None:
        """Exécute une requête SQL sans retour de données."""
        with self.engine.begin() as conn:
            conn.execute(text(query))

    # ------------------------------------------------------------------
    # Utilitaires privées
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_for_sql(df: pd.DataFrame) -> pd.DataFrame:
        """Nettoie un DataFrame pour l'écriture SQL (types incompatibles)."""
        df = df.copy()

        period_cols = [c for c in df.columns if isinstance(df[c].dtype, pd.PeriodDtype)]
        for c in period_cols:
            df[c] = df[c].astype(str)

        for c in df.select_dtypes(include=["datetime64[ns, UTC]", "datetimetz"]).columns:
            try:
                df[c] = df[c].dt.tz_localize(None)
            except Exception:
                df[c] = df[c].dt.tz_convert(None)

        obj_cols = df.select_dtypes(include=["object"]).columns.difference(period_cols)
        df[obj_cols] = df[obj_cols].astype(str)

        return df
