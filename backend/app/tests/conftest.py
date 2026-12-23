import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import Base, get_db

# Under `pytest -n auto` (pytest-xdist) each worker gets its own SQLite file
# (test-gw0.db, test-gw1.db, ...) so parallel workers never write to the same
# database. A plain `pytest` run keeps using test.db.
_WORKER = os.environ.get("PYTEST_XDIST_WORKER")
_DB_FILE = f"test-{_WORKER}.db" if _WORKER else "test.db"
SQLALCHEMY_DATABASE_URL = f"sqlite:///./{_DB_FILE}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if _WORKER:  # worker files are throwaway; remove them so they don't pile up
        engine.dispose()
        try:
            os.remove(_DB_FILE)
        except OSError:
            pass

@pytest.fixture(autouse=True)
def _reset_login_guard():
    """Clear brute-force counters between tests.

    TestClient presents one fixed client address, so every test shares a bucket
    and the suite would throttle itself midway through — surfacing as a confusing
    KeyError('access_token') rather than an obvious 429. Autouse so a new test
    file cannot forget it. No-ops when Redis is unreachable (the guard fails open
    there anyway, so there is nothing to clear).
    """
    from app.domains.identity.services import login_guard
    login_guard.reset_all()
    yield


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
