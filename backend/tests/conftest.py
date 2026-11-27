
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.deps import get_db
from app.db.session import POSTGRES_DB_URL
from app.main import app

# Import models so their tables are registered in Base.metadata.
from app.models.conversations import Conversations, Messages  # noqa: F401
from app.models.user import Users  # noqa: F401

# Always use a dedicated test database.
TEST_DATABASE_NAME = "ai-assistant-test-db"

test_database_url = make_url(POSTGRES_DB_URL).set(
    database=TEST_DATABASE_NAME
)

# Safety check: never allow tests to use the development database.
if test_database_url.database != TEST_DATABASE_NAME:
    raise RuntimeError("Incorrect test database configuration!")

test_engine = create_engine(test_database_url)


@pytest.fixture(scope="session", autouse=True)
def create_test_schema():
    """Create tables once before the test suite."""
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture
def db_session(create_test_schema):
    """Provide an isolated database transaction to each test."""
    connection = test_engine.connect()
    transaction = connection.begin()

    session = Session(
    bind=connection,
    join_transaction_mode="create_savepoint",
)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """Override the application's database dependency."""
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)
