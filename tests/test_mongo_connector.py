"""
tests/test_mongo_connector.py — Tests unitaires MongoConnector
Usage : python -m pytest tests/test_mongo_connector.py -v
"""

import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, PyMongoError

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.connectors.mongo_connector import MongoConnector


# ============================================================
# FIXTURE
# ============================================================

@pytest.fixture
def connector():
    mc = MongoConnector(uri="mongodb://localhost:27017", database="test_db")
    mc._client = MagicMock()
    mc._db     = MagicMock()
    return mc


# ============================================================
# connect()
# ============================================================

def test_connect_success():
    with patch("src.connectors.mongo_connector.MongoClient") as mock_client:
        mock_client.return_value.__getitem__.return_value = MagicMock()
        mc = MongoConnector()
        result = mc.connect()
        assert result is mc

def test_connect_raises_connection_failure():
    with patch("src.connectors.mongo_connector.MongoClient", side_effect=ConnectionFailure("timeout")):
        with pytest.raises(ConnectionFailure):
            MongoConnector().connect()

def test_connect_raises_server_selection_timeout():
    with patch("src.connectors.mongo_connector.MongoClient", side_effect=ServerSelectionTimeoutError("no server")):
        with pytest.raises(ServerSelectionTimeoutError):
            MongoConnector().connect()


# ============================================================
# test_connection()
# ============================================================

def test_test_connection_returns_int(connector):
    connector._db.list_collection_names.return_value = ["col1", "col2", "col3"]
    assert connector.test_connection() == 3

def test_test_connection_raises_on_error(connector):
    connector._db.list_collection_names.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.test_connection()


# ============================================================
# list_collections()
# ============================================================

def test_list_collections_returns_list(connector):
    connector._db.list_collection_names.return_value = ["profiles", "publications"]
    result = connector.list_collections()
    assert isinstance(result, list)
    assert "profiles" in result

def test_list_collections_raises_on_error(connector):
    connector._db.list_collection_names.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.list_collections()


# ============================================================
# count_documents()
# ============================================================

def test_count_documents_returns_int(connector):
    connector._db.__getitem__.return_value.count_documents.return_value = 42
    assert connector.count_documents("profiles") == 42

def test_count_documents_raises_on_error(connector):
    connector._db.__getitem__.return_value.count_documents.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.count_documents("profiles")


# ============================================================
# read_collection()
# ============================================================

def test_read_collection_returns_dataframe(connector):
    docs = [{"url": "https://instagram.com/a"}, {"url": "https://facebook.com/b"}]
    connector._db.__getitem__.return_value.find.return_value = iter(docs)
    df = connector.read_collection("profiles")
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2

def test_read_collection_raises_on_error(connector):
    connector._db.__getitem__.return_value.find.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.read_collection("profiles")


# ============================================================
# read_profiles()
# ============================================================

def test_read_profiles_returns_dataframe(connector):
    from bson import ObjectId
    docs = [{"_id": ObjectId(), "url": "https://instagram.com/x",
             "school_id": [1], "nb_followers": 100, "type": "officiel"}]
    connector._db.__getitem__.return_value.find.return_value = iter(docs)
    df = connector.read_profiles()
    assert isinstance(df, pd.DataFrame)

def test_read_profiles_raises_on_error(connector):
    connector._db.__getitem__.return_value.find.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.read_profiles()


# ============================================================
# read_publications()
# ============================================================

def test_read_publications_returns_dataframe(connector):
    from bson import ObjectId
    docs = [{"_id": ObjectId(), "profile_id": ObjectId(), "likes": 10,
             "number_of_comments": 2, "url": "https://instagram.com/p/1",
             "created_at": "2024-01-01"}]
    connector._db.__getitem__.return_value.find.return_value = iter(docs)
    df = connector.read_publications()
    assert isinstance(df, pd.DataFrame)

def test_read_publications_raises_on_error(connector):
    connector._db.__getitem__.return_value.find.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.read_publications()


# ============================================================
# get_platform_distribution()
# ============================================================

def test_get_platform_distribution_returns_dataframe(connector):
    connector._db.__getitem__.return_value.aggregate.return_value = iter([
        {"platform": "Instagram", "count": 50},
        {"platform": "Facebook",  "count": 30},
    ])
    df = connector.get_platform_distribution("profiles")
    assert isinstance(df, pd.DataFrame)
    assert "platform" in df.columns

def test_get_platform_distribution_raises_on_error(connector):
    connector._db.__getitem__.return_value.aggregate.side_effect = PyMongoError("erreur")
    with pytest.raises(PyMongoError):
        connector.get_platform_distribution("profiles")
