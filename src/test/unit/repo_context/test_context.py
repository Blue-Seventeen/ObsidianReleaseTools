"""Tests for repository context management."""

import pytest
import tempfile
from pathlib import Path

from src.main.repo_context.context import RepoContext


class TestRepoContext:
    """Test cases for RepoContext."""

    def test_from_explicit(self, tmp_path: Path):
        """Test creating context from explicit repository root."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path, repo_id="test-repo-123")

        assert context.repo_root == str(repo_path)
        assert context.repo_id == "test-repo-123"
        assert context.runtime_dir == str(repo_path / ".hack3rxPublisher")
        assert context.runtime_db_path == str(repo_path / ".hack3rxPublisher" / "runtime.db")
        assert context.source == "explicit_override"
        assert context.is_active is False

    def test_from_vault_path(self, tmp_path: Path):
        """Test creating context from vault path."""
        vault_path = tmp_path / "my_vault"
        vault_path.mkdir()

        context = RepoContext.from_vault_path(vault_path)

        assert context.repo_root == str(vault_path)
        assert context.source == "vault_fallback"
        assert context.runtime_dir == str(vault_path / ".hack3rxPublisher")

    def test_with_attachments(self, tmp_path: Path):
        """Test context with attachments directory."""
        vault_path = tmp_path / "my_vault"
        vault_path.mkdir()
        (vault_path / "attachments").mkdir()

        context = RepoContext.from_vault_path(vault_path)

        assert context.attachment_root == str(vault_path / "attachments")

    def test_without_attachments(self, tmp_path: Path):
        """Test context without attachments directory."""
        vault_path = tmp_path / "my_vault"
        vault_path.mkdir()

        context = RepoContext.from_vault_path(vault_path)

        assert context.attachment_root == str(vault_path)

    def test_validate_success(self, tmp_path: Path):
        """Test validation with valid repository."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context = RepoContext.from_explicit(repo_path)
        assert context.validate() is True

    def test_validate_missing_repo(self):
        """Test validation with missing repository."""
        context = RepoContext(repo_root="/non/existent/path")
        assert context.validate() is False

    def test_fingerprint_computation(self, tmp_path: Path):
        """Test fingerprint computation consistency."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        context1 = RepoContext.from_explicit(repo_path)
        context2 = RepoContext.from_explicit(repo_path)

        # Fingerprints must be stable so runtime.db rows remain readable after restart.
        assert context1.repo_fingerprint == context2.repo_fingerprint
        assert context1.repo_id == context2.repo_id
        assert len(context1.repo_fingerprint) == 32  # MD5 hash length

    def test_serialization(self, tmp_path: Path):
        """Test context serialization and deserialization."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()

        original = RepoContext.from_explicit(repo_path, repo_id="test-repo")

        # Serialize to dict
        data = original.to_dict()

        # Deserialize from dict
        restored = RepoContext.from_dict(data)

        assert restored.repo_id == original.repo_id
        assert restored.repo_root == original.repo_root
        assert restored.source == original.source
