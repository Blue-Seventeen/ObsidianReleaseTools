"""Repository selector migration from legacy vault_path to shared context."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import json
import hashlib

from src.main.config.loader import load_config_payload, save_config_payload
from src.main.infra.db import SQLiteDatabase
from src.main.migration.base import (
    BaseMigrator,
    MigrationResult,
    MigrationContext,
)


@dataclass
class RepositoryContext:
    """Shared repository context for active repo selection."""
    repo_id: str = ""
    repo_root: str = ""
    repo_fingerprint: str = ""
    runtime_dir: str = ""
    runtime_db_path: str = ""
    source: str = ""  # How repo was determined: "override", "context", "fallback"
    override_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_id": self.repo_id,
            "repo_root": self.repo_root,
            "repo_fingerprint": self.repo_fingerprint,
            "runtime_dir": self.runtime_dir,
            "runtime_db_path": self.runtime_db_path,
            "source": self.source,
            "override_reason": self.override_reason
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RepositoryContext":
        return cls(
            repo_id=data.get("repo_id", ""),
            repo_root=data.get("repo_root", ""),
            repo_fingerprint=data.get("repo_fingerprint", ""),
            runtime_dir=data.get("runtime_dir", ""),
            runtime_db_path=data.get("runtime_db_path", ""),
            source=data.get("source", ""),
            override_reason=data.get("override_reason", "")
        )


@dataclass
class MigrationWarning:
    """Migration warning for tracking issues."""
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    severity: str = "warning"  # warning, error, info

    def to_dict(self) -> dict[str, Any]:
        """Convert warning to dictionary for serialization."""
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
            "severity": self.severity
        }


class RepoSelectorMigrator(BaseMigrator):
    """Migrate repository selector from legacy vault_path to shared context."""

    def __init__(self, context: MigrationContext, dry_run: bool = False) -> None:
        super().__init__(context, dry_run)
        self.shared_context_file = self.context.root_path / "res" / "metadata" / "shared_context.json"
        self.warnings: list[MigrationWarning] = []

    def get_name(self) -> str:
        return "RepoSelectorMigrator"

    def migrate(self) -> MigrationResult:
        """Execute repository selector migration."""
        try:
            # Get legacy vault_path
            legacy_vault_path = self._get_legacy_vault_path()

            # Create repository context from legacy path
            repo_context = self._create_repo_context(legacy_vault_path)

            # Create or update repository profile
            if not self.dry_run:
                self._create_repository_profile(repo_context)
                self._save_shared_context(repo_context)

            return MigrationResult(
                success=True,
                message=f"Repository selector migrated from {legacy_vault_path} to shared context",
                details={
                    "legacy_vault_path": legacy_vault_path,
                    "repo_context": repo_context.to_dict(),
                    "warnings": [w.to_dict() for w in self.warnings],
                    "dry_run": self.dry_run
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Repository selector migration failed: {str(e)}",
                error=str(e),
                details={"warnings": [w.to_dict() for w in self.warnings]}
            )

    def rollback(self) -> MigrationResult:
        """Rollback repository selector migration."""
        try:
            # Remove shared context
            if not self.dry_run and self.shared_context_file.exists():
                self.shared_context_file.unlink()

            # Remove repository profile if created
            if not self.dry_run and self.context.runtime_db:
                # Find and remove the created profile
                self._cleanup_repository_profile()

            return MigrationResult(
                success=True,
                message="Repository selector migration rolled back",
                details={
                    "dry_run": self.dry_run
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Repository selector rollback failed: {str(e)}",
                error=str(e)
            )

    def _get_legacy_vault_path(self) -> str:
        """Get legacy vault_path from config."""
        app_config = load_config_payload("app.json", root_path=self.context.root_path)
        vault_path = app_config.get("vault_path")

        if not vault_path:
            warning = MigrationWarning(
                code="no_vault_path",
                message="No legacy vault_path found in configuration",
                severity="warning"
            )
            self.warnings.append(warning)
            return ""

        return str(Path(vault_path).resolve())

    def _create_repo_context(self, vault_path: str) -> RepositoryContext:
        """Create repository context from legacy vault_path."""
        if not vault_path:
            # No vault_path - create empty context
            return RepositoryContext(
                repo_id="",
                repo_root="",
                repo_fingerprint="",
                runtime_dir="",
                runtime_db_path="",
                source="none",
                override_reason="no legacy vault_path"
            )

        # Create repository ID and fingerprint
        repo_root = Path(vault_path).resolve()
        repo_id = self._generate_repo_id(repo_root)
        repo_fingerprint = self._generate_fingerprint(repo_root)

        # Create runtime paths
        runtime_dir = str(repo_root / ".hack3rxPublisher")
        runtime_db_path = str(Path(repo_root) / ".hack3rxPublisher" / "runtime.db")

        repo_context = RepositoryContext(
            repo_id=repo_id,
            repo_root=str(repo_root),
            repo_fingerprint=repo_fingerprint,
            runtime_dir=runtime_dir,
            runtime_db_path=runtime_db_path,
            source="fallback",  # Coming from legacy vault_path fallback
            override_reason="legacy vault_path migration"
        )

        return repo_context

    def _generate_repo_id(self, repo_root: Path) -> str:
        """Generate a consistent repo ID from path."""
        # Create ID based on last parts of path
        parts = list(repo_root.parts[-3:])  # Take last 3 parts
        return "_".join([part.replace("/", "_") for part in parts])

    def _generate_fingerprint(self, repo_root: Path) -> str:
        """Generate a fingerprint for the repository."""
        # Create a simple hash-based fingerprint
        return hashlib.md5(str(repo_root).encode()).hexdigest()

    def _create_repository_profile(self, repo_context: RepositoryContext) -> None:
        """Create repository profile in runtime database."""
        if not self.context.runtime_db:
            return

        # Check if profile already exists
        existing = self.context.runtime_db.fetch_one(
            "SELECT repo_id FROM repository_profile WHERE repo_id = ?",
            (repo_context.repo_id,)
        )

        if existing:
            # Update existing profile
            self.context.runtime_db.execute(
                """
                UPDATE repository_profile
                SET repo_root = ?, repo_fingerprint = ?, attachment_root = ?,
                    status = 'active', updated_at = datetime('now')
                WHERE repo_id = ?
                """,
                (
                    repo_context.repo_root,
                    repo_context.repo_fingerprint,
                    str(Path(repo_context.repo_root) / "assets"),
                    repo_context.repo_id
                )
            )
        else:
            # Create new profile
            self.context.runtime_db.execute(
                """
                INSERT INTO repository_profile
                (repo_id, repo_name, repo_root, attachment_root, repo_fingerprint,
                 status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    repo_context.repo_id,
                    self._get_repo_name(repo_context.repo_root),
                    repo_context.repo_root,
                    str(Path(repo_context.repo_root) / "assets"),
                    repo_context.repo_fingerprint,
                    "active",
                    "now",
                    "now"
                )
            )

    def _save_shared_context(self, repo_context: RepositoryContext) -> None:
        """Save shared context to file."""
        self.shared_context_file.parent.mkdir(parents=True, exist_ok=True)
        context_data = {
            "repo_context": repo_context.to_dict(),
            "created_at": "now",
            "migrated_from_vault_path": True
        }

        with open(self.shared_context_file, "w", encoding="utf-8") as f:
            json.dump(context_data, f, ensure_ascii=False, indent=2)

    def _cleanup_repository_profile(self) -> None:
        """Clean up repository profile created during migration."""
        if not self.context.runtime_db:
            return

        # Remove the profile created by migrator
        self.context.runtime_db.execute(
            "DELETE FROM repository_profile WHERE override_reason LIKE '%legacy vault_path%'"
        )

    def _get_repo_name(self, repo_root: str) -> str:
        """Get repository name from path."""
        path = Path(repo_root)
        return path.name if path.name else "untitled"

    def get_shared_context(self) -> RepositoryContext | None:
        """Get current shared context if exists."""
        if not self.shared_context_file.exists():
            return None

        try:
            with open(self.shared_context_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return RepositoryContext.from_dict(data.get("repo_context", {}))
        except Exception:
            return None

    def is_using_shared_context(self) -> bool:
        """Check if shared context is being used."""
        context = self.get_shared_context()
        return context is not None

    def update_context(self, repo_id: str | None = None, repo_root: str | None = None, override_reason: str = "") -> MigrationResult:
        """Update shared context with new values."""
        try:
            # Load existing context or create new one
            context = self.get_shared_context()
            if not context:
                context = RepositoryContext()

            # Update values
            if repo_id:
                context.repo_id = repo_id
                context.source = "override"
                context.override_reason = override_reason
            elif repo_root:
                context.repo_root = repo_root
                context.source = "override"
                context.override_reason = override_reason
                # Recalculate dependent fields
                context.repo_id = self._generate_repo_id(Path(repo_root))
                context.repo_fingerprint = self._generate_fingerprint(Path(repo_root))
                context.runtime_dir = str(Path(repo_root) / ".hack3rxPublisher")
                context.runtime_db_path = str(Path(repo_root) / ".hack3rxPublisher" / "runtime.db")

            if not self.dry_run:
                self._create_repository_profile(context)
                self._save_shared_context(context)

            return MigrationResult(
                success=True,
                message="Shared context updated",
                details=context.to_dict()
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Context update failed: {str(e)}",
                error=str(e)
            )

    def get_active_repo_runtime_path(self) -> str | None:
        """Get active repository runtime path."""
        context = self.get_shared_context()
        if context and context.runtime_db_path:
            return context.runtime_db_path
        return None

    def resolve_runtime_db_path(self, article_id: str = "", force_fallback: bool = False) -> str | None:
        """
        Resolve runtime database path using shared context.

        Priority order:
        1. Shared context (if exists and not forcing fallback)
        2. Fallback from legacy vault_path (if forcing fallback or no context)
        """
        if not force_fallback and self.is_using_shared_context():
            context = self.get_shared_context()
            return context.runtime_db_path if context else None

        # Fallback to legacy vault_path
        legacy_vault_path = self._get_legacy_vault_path()
        if legacy_vault_path:
            return str(Path(legacy_vault_path) / ".hack3rxPublisher" / "runtime.db")

        return None

    def validate_shared_context(self) -> tuple[bool, list[str]]:
        """Validate shared context."""
        warnings = []
        passed = True

        # Check if shared context file exists
        if not self.shared_context_file.exists():
            passed = False
            warnings.append("Shared context file does not exist")

        # Check if repo profile exists in database
        if self.context.runtime_db:
            existing = self.context.runtime_db.fetch_one(
                "SELECT COUNT(*) as count FROM repository_profile WHERE status = 'active'"
            )
            if existing["count"] == 0:
                passed = False
                warnings.append("No active repository profile found in database")

        return passed, warnings


__all__ = [
    "RepositoryContext",
    "MigrationWarning",
    "RepoSelectorMigrator",
]
