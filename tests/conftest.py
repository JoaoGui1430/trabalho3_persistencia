import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.database import get_db
from app.main import app
from scripts.importar_dados import importar_todos


@pytest.fixture(scope='session')
def db():
    client = MongoClient(os.getenv('MONGODB_TEST_URI', 'mongodb://127.0.0.1:27017'),
                         serverSelectionTimeoutMS=3000, tz_aware=True)
    client.admin.command('ping')
    name = 'trabalho3_test_' + uuid4().hex
    database = client[name]
    try:
        importar_todos(database)
        yield database
    finally:

        assert name.startswith('trabalho3_test_') and len(name) == len('trabalho3_test_') + 32
        client.drop_database(name)
        client.close()


@pytest.fixture
def api(db):
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
