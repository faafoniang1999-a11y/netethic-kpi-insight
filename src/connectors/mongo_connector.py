"""
src/connectors/mongo_connector.py
Classe MongoConnector — gestion de la connexion et des requêtes MongoDB.
"""

import logging
import pandas as pd
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, PyMongoError
from src.config import (
    MONGO_URI, MONGO_DATABASE, MONGO_TIMEOUT,
    COLLECTION_PROFILE, COLLECTION_PUBLICATION
)

logger = logging.getLogger(__name__)


class MongoConnector:
    """
    Gère la connexion et les opérations sur la base MongoDB.
    """

    def __init__(
        self,
        uri: str = MONGO_URI,
        database: str = MONGO_DATABASE,
        timeout: int = MONGO_TIMEOUT
    ):
        self._uri      = uri
        self._database = database
        self._timeout  = timeout
        self._client   = None
        self._db       = None

    # ------------------------------------------------------------------
    # Connexion
    # ------------------------------------------------------------------

    def connect(self):
        """Initialise le client MongoDB."""
        try:
            self._client = MongoClient(
                self._uri,
                serverSelectionTimeoutMS=self._timeout
            )
            self._db = self._client[self._database]
            logger.info("MongoDB : connexion établie — base '%s'", self._database)
            return self
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error("MongoDB : échec de connexion — %s", e)
            raise
        except Exception as e:
            logger.error("MongoDB : erreur inattendue lors de la connexion — %s", e)
            raise

    def test_connection(self) -> int:
        """Teste la connexion et retourne le nombre de collections."""
        try:
            return len(self._db.list_collection_names())
        except Exception as e:
            logger.error("MongoDB : échec du test de connexion — %s", e)
            raise

    @property
    def db(self):
        if self._db is None:
            self.connect()
        return self._db

    # ------------------------------------------------------------------
    # Inventaire
    # ------------------------------------------------------------------

    def list_collections(self) -> list:
        """Retourne la liste de toutes les collections."""
        try:
            return self.db.list_collection_names()
        except PyMongoError as e:
            logger.error("MongoDB : impossible de lister les collections — %s", e)
            raise

    def get_collection_stats(self, collection_name: str) -> dict:
        """Retourne les statistiques de base d'une collection."""
        try:
            col       = self.db[collection_name]
            doc_count = col.count_documents({})
            sample    = list(col.find({}, {"_id": 0}).limit(1))
            fields    = list(sample[0].keys()) if sample else []

            return {
                "collection_name": collection_name,
                "doc_count":       doc_count,
                "sample_fields":   fields,
            }
        except PyMongoError as e:
            logger.error("MongoDB : erreur stats collection '%s' — %s", collection_name, e)
            raise

    def count_documents(self, collection_name: str, query: dict = None) -> int:
        """Compte les documents d'une collection."""
        try:
            return self.db[collection_name].count_documents(query or {})
        except PyMongoError as e:
            logger.error("MongoDB : erreur count '%s' — %s", collection_name, e)
            raise

    # ------------------------------------------------------------------
    # Lecture
    # ------------------------------------------------------------------

    def read_collection(
        self,
        collection_name: str,
        query: dict = None,
        projection: dict = None,
        limit: int = None
    ) -> pd.DataFrame:
        """
        Charge une collection MongoDB en DataFrame.
        """
        try:
            col    = self.db[collection_name]
            proj   = projection or {"_id": 0}
            cursor = col.find(query or {}, proj)

            if limit:
                cursor = cursor.limit(limit)

            df = pd.DataFrame(list(cursor))
            logger.info("MongoDB : '%s' — %d documents chargés", collection_name, len(df))
            return df
        except PyMongoError as e:
            logger.error("MongoDB : erreur lecture '%s' — %s", collection_name, e)
            raise

    def read_profiles(self) -> pd.DataFrame:
        """
        Charge les profils des écoles depuis MongoDB.
        Filtre les profils sans school_id.
        """
        try:
            projection = {
                "_id":          1,
                "url":          1,
                "type":         1,
                "school_id":    1,
                "nb_followers": 1,
            }
            query = {
                "school_id": {"$exists": True, "$not": {"$size": 0}}
            }
            raw = list(self.db[COLLECTION_PROFILE].find(query, projection))
            df = pd.DataFrame(raw)
            logger.info("MongoDB : %d profils chargés", len(df))
            return df
        except PyMongoError as e:
            logger.error("MongoDB : erreur lecture profils — %s", e)
            raise

    def read_publications(self) -> pd.DataFrame:
        """
        Charge les publications depuis MongoDB.
        """
        try:
            projection = {
                "_id":                   1,
                "profile_id":            1,
                "likes":                 1,
                "number_of_comments":    1,
                "url":                   1,
                "created_at":            1,
            }
            raw = list(self.db[COLLECTION_PUBLICATION].find({}, projection))
            df = pd.DataFrame(raw)
            logger.info("MongoDB : %d publications chargées", len(df))
            return df
        except PyMongoError as e:
            logger.error("MongoDB : erreur lecture publications — %s", e)
            raise

    def get_platform_distribution(
        self,
        collection_name: str,
        platform_field: str = "type"
    ) -> pd.DataFrame:
        """Agrège le nombre de documents par plateforme."""
        try:
            pipeline = [
                {"$group": {"_id": f"${platform_field}", "count": {"$sum": 1}}},
                {"$sort":  {"count": -1}},
                {"$project": {"platform": "$_id", "count": 1, "_id": 0}},
            ]
            results = list(self.db[collection_name].aggregate(pipeline))
            return pd.DataFrame(results)
        except PyMongoError as e:
            logger.error("MongoDB : erreur distribution plateforme '%s' — %s", collection_name, e)
            raise
