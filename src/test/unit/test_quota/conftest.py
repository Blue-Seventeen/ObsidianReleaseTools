"""Test fixtures for quota service tests."""

import tempfile
from pathlib import Path

import pytest

from src.main.infra.migration import initialize_privacy_db
from src.main.quota.service import QuotaService


@pytest.fixture
def test_db_path():
    """Create a temporary test database with schema initialized."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_privacy.db"
        # Initialize database schema
        initialize_privacy_db(db_path)
        yield db_path


@pytest.fixture
def quota_service(test_db_path):
    """Create a quota service with test database."""
    # Create a temporary directory structure for the service
    service_root = test_db_path.parent / "service_root"
    service_root.mkdir(exist_ok=True)
    db_dir = service_root / "res" / "db"
    db_dir.mkdir(parents=True, exist_ok=True)

    # Copy the initialized database to the service location
    import shutil
    shutil.copy(test_db_path, db_dir / "privacy.db")

    # Create service with the test root path
    service = QuotaService(root_path=service_root)
    return service


@pytest.fixture
def clean_quota_service():
    """Create a quota service with a fresh database for each test."""
    with tempfile.TemporaryDirectory() as tmpdir:
        service_root = Path(tmpdir) / "service_root"
        service_root.mkdir(parents=True, exist_ok=True)
        db_dir = service_root / "res" / "db"
        db_dir.mkdir(parents=True, exist_ok=True)

        # Initialize database at the service location
        db_path = db_dir / "privacy.db"
        initialize_privacy_db(db_path)

        service = QuotaService(root_path=service_root)
        yield service
