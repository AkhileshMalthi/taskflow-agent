import pytest
from sqlalchemy import create_engine, text
from testcontainers.community.postgres import PostgresContainer

from taskflow.storage.database import Storage
from taskflow.storage.migrate import upgrade_database


@pytest.fixture(scope="session")
def database_url():
    with PostgresContainer("postgres:16-alpine", driver="psycopg") as postgres:
        # On Windows, "localhost" tries IPv6 first and each connection takes seconds
        url = postgres.get_connection_url().replace("@localhost:", "@127.0.0.1:")
        upgrade_database(url)
        yield url


@pytest.fixture
def storage(database_url):
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE discussions, messages, tasks CASCADE"))
    engine.dispose()
    storage = Storage(database_url)
    yield storage
    storage.close()
