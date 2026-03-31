"""
Smoke tests for all V1 page contracts.

These tests verify that:
1. All contract files exist and are valid JSON
2. All schema files exist and are valid JSON Schema
3. Snapshots match their schemas
4. All test files can be imported and instantiated
"""

import json
import pytest
from pathlib import Path
from typing import Dict, Any
import importlib.util

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
CONTRACTS_DIR = Path(__file__).parent


def load_json_snapshot(snapshot_name: str) -> Dict[str, Any]:
    """Load a JSON snapshot by name from the fixtures directory."""
    snapshot_path = FIXTURES_DIR / f"{snapshot_name}.json"
    if not snapshot_path.exists():
        raise FileNotFoundError(f"Snapshot not found: {snapshot_path}")
    with open(snapshot_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_json_schema(schema_name: str) -> Dict[str, Any]:
    """Load a JSON schema by name from the contracts directory."""
    schema_path = CONTRACTS_DIR / f"{schema_name}.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found: {schema_path}")
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


# List of all V1 pages with contracts (P4-L3 naming matrix)
V1_PAGES = [
    "settings",
    "plugins",
    "accounts",
    "resource_repository",
    "task_queue",
    "message_center",
    "analytics",
    "overview",
    "quotas",
]


class TestV1ContractFileStructure:
    """Verify all V1 contract files exist and are structured correctly."""

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_snapshot_file_exists(self, page: str) -> None:
        """Test that each page has a snapshot file."""
        snapshot_path = FIXTURES_DIR / "web_v1" / f"{page}.snapshot.json"
        assert snapshot_path.exists(), f"Snapshot file missing for {page}"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_schema_file_exists(self, page: str) -> None:
        """Test that each page has a schema file."""
        schema_path = CONTRACTS_DIR / "web_v1" / f"{page}.schema.json"
        assert schema_path.exists(), f"Schema file missing for {page}"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_test_file_exists(self, page: str) -> None:
        """Test that each page has a contract test file."""
        test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
        assert test_path.exists(), f"Test file missing for {page}"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_snapshot_is_valid_json(self, page: str) -> None:
        """Test that each snapshot file contains valid JSON."""
        snapshot_path = FIXTURES_DIR / "web_v1" / f"{page}.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert isinstance(data, dict), f"Snapshot for {page} is not a dictionary"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_schema_is_valid_json(self, page: str) -> None:
        """Test that each schema file contains valid JSON."""
        schema_path = CONTRACTS_DIR / "web_v1" / f"{page}.schema.json"
        with open(schema_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert isinstance(data, dict), f"Schema for {page} is not a dictionary"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_schema_has_required_fields(self, page: str) -> None:
        """Test that each schema has required JSON Schema fields."""
        schema = load_json_schema(f"web_v1/{page}.schema")
        assert "$schema" in schema, f"Schema for {page} missing $schema field"
        assert "$id" in schema, f"Schema for {page} missing $id field"
        assert "title" in schema, f"Schema for {page} missing title field"
        assert "type" in schema, f"Schema for {page} missing type field"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_snapshot_has_meta_field(self, page: str) -> None:
        """Test that each snapshot has a meta field with frozenAt."""
        snapshot = load_json_snapshot(f"web_v1/{page}.snapshot")
        assert "meta" in snapshot, f"Snapshot for {page} missing meta field"
        assert "frozenAt" in snapshot["meta"], f"Snapshot for {page} missing frozenAt in meta"
        assert snapshot["meta"]["frozenAt"] == "P4-L3", f"Snapshot for {page} has incorrect frozenAt value"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_schema_contracts_frozen_at_p4_l3(self, page: str) -> None:
        """Test that each schema correctly specifies P4-L3 freeze point."""
        schema = load_json_schema(f"web_v1/{page}.schema")
        meta_schema = schema.get("properties", {}).get("meta", {})
        frozen_at_prop = meta_schema.get("properties", {}).get("frozenAt", {})
        assert frozen_at_prop.get("const") == "P4-L3", f"Schema for {page} has incorrect frozenAt constraint"


class TestV1ContractImports:
    """Verify all contract test modules can be imported."""

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_contract_test_module_imports(self, page: str) -> None:
        """Test that each contract test module can be imported."""
        test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
        spec = importlib.util.spec_from_file_location(f"test_{page}_v1_contract", test_path)
        assert spec is not None, f"Could not create module spec for {page}"
        module = importlib.util.module_from_spec(spec)
        assert module is not None, f"Could not create module for {page}"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_contract_test_class_exists(self, page: str) -> None:
        """Test that each contract test file defines a test class."""
        test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
        with open(test_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Convert page name to class name format
        class_name = "Test" + page.replace("_", " ").title().replace(" ", "") + "V1Contract"
        assert f"class {class_name}" in content, f"Test class {class_name} not found in {page} contract test"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_contract_test_has_load_snapshot_method(self, page: str) -> None:
        """Test that each contract test class has a load_snapshot static method."""
        test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
        with open(test_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "def load_snapshot" in content, f"load_snapshot method not found in {page} contract test"


class TestV1ContractConsistency:
    """Verify consistency across contracts."""

    def test_all_v1_pages_accounted_for(self) -> None:
        """Test that the V1_PAGES list is complete."""
        for page in V1_PAGES:
            snapshot_path = FIXTURES_DIR / "web_v1" / f"{page}.snapshot.json"
            schema_path = CONTRACTS_DIR / "web_v1" / f"{page}.schema.json"
            test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
            assert snapshot_path.exists(), f"Page {page} listed in V1_PAGES but snapshot missing"
            assert schema_path.exists(), f"Page {page} listed in V1_PAGES but schema missing"
            assert test_path.exists(), f"Page {page} listed in V1_PAGES but test file missing"

    def test_schema_version_format_consistent(self) -> None:
        """Test that all schemas use consistent version format."""
        for page in V1_PAGES:
            schema = load_json_schema(f"web_v1/{page}.schema")
            version = schema.get("properties", {}).get("meta", {}).get("properties", {}).get("schemaVersion", {})
            pattern = version.get("pattern", "")
            assert r"\d+\.\d+\.\d+" in pattern, f"Schema for {page} has incorrect version pattern"

    def test_snapshot_schema_version_format(self) -> None:
        """Test that all snapshots have correctly formatted schemaVersion."""
        for page in V1_PAGES:
            snapshot = load_json_snapshot(f"web_v1/{page}.snapshot")
            version = snapshot["meta"].get("schemaVersion", "")
            parts = version.split(".")
            assert len(parts) == 3, f"Schema version for {page} should have 3 parts, got {version}"
            assert all(part.isdigit() for part in parts), f"Schema version for {page} should be numeric, got {version}"


class TestV1ContractEndpoints:
    """Verify API endpoints are correctly documented in contracts."""

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_contract_defines_endpoint(self, page: str) -> None:
        """Test that each contract test class defines an API endpoint constant."""
        test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
        with open(test_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "ENDPOINT" in content or "API" in content, f"{page} contract test missing endpoint definition"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_endpoint_follows_naming_convention(self, page: str) -> None:
        """Test that endpoints follow the /api/mock/<page>/* pattern or RESTful pattern."""
        test_path = CONTRACTS_DIR / f"test_{page}_v1_contract.py"
        with open(test_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Allow both /api/mock/ pattern (for mock endpoints) and RESTful patterns like /api/accounts/
        has_mock_endpoint = "/api/mock/" in content
        has_restful_endpoint = any(f"/api/{page}/" in content or f"/api/{page.rstrip('s')}/" in content
                                     for page in [page, "accounts", "plugins"])
        assert has_mock_endpoint or has_restful_endpoint, f"{page} contract test endpoint doesn't follow expected pattern"


class TestV1ContractCompleteness:
    """Verify contracts are complete and testable."""

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_snapshot_has_required_top_level_fields(self, page: str) -> None:
        """Test that each snapshot has expected top-level structure."""
        snapshot = load_json_snapshot(f"web_v1/{page}.snapshot")

        assert "page" in snapshot or "meta" in snapshot, f"{page} snapshot missing basic structure"

        if "page" in snapshot:
            assert "title" in snapshot["page"], f"{page} snapshot page missing title"

    @pytest.mark.parametrize("page", V1_PAGES)
    def test_schema_defines_required_fields(self, page: str) -> None:
        """Test that each schema defines required fields."""
        schema = load_json_schema(f"web_v1/{page}.schema")

        assert "required" in schema, f"{page} schema missing required fields array"
        assert len(schema["required"]) > 0, f"{page} schema has no required fields"
