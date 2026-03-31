"""Current active repository context management."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RepoContext:
    """Current active repository context shared across modules.

    This class provides a unified way to access the current active repository
    information and runtime database paths. It serves as the single source of
    truth for repository-level operations.
    """

    # Core repository identification
    repo_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    repo_root: str = ""
    repo_fingerprint: str = ""

    # Runtime database paths
    runtime_dir: str = ""
    runtime_db_path: str = ""

    # Source information for debugging
    source: str = "unknown"  # "explicit_override", "shared_context", "vault_fallback"

    # Metadata
    attachment_root: str = ""
    default_locale: str = "zh-CN"
    default_timezone: str = "Asia/Shanghai"

    # Runtime state
    is_active: bool = False

    @classmethod
    def from_vault_path(cls, vault_path: str | Path) -> "RepoContext":
        """Create context from vault path (legacy fallback)."""
        path = Path(vault_path).resolve()
        fingerprint = cls._compute_fingerprint(path)

        runtime_dir = str((path / ".hack3rxPublisher").resolve())
        runtime_db_path = str((path / ".hack3rxPublisher" / "runtime.db").resolve())
        attachment_root = str((path / "attachments").resolve()) if (path / "attachments").exists() else str(path)

        # Ensure runtime directory exists
        Path(runtime_dir).mkdir(parents=True, exist_ok=True)

        return cls(
            repo_root=str(path),
            repo_fingerprint=fingerprint,
            runtime_dir=runtime_dir,
            runtime_db_path=runtime_db_path,
            attachment_root=attachment_root,
            source="vault_fallback",
        )

    @classmethod
    def from_explicit(cls, repo_root: str | Path, repo_id: str | None = None) -> "RepoContext":
        """Create context from explicit repository root."""
        path = Path(repo_root).resolve()
        fingerprint = cls._compute_fingerprint(path)
        repo_id = repo_id or str(uuid.uuid4())

        runtime_dir = str((path / ".hack3rxPublisher").resolve())
        runtime_db_path = str((path / ".hack3rxPublisher" / "runtime.db").resolve())
        attachment_root = str((path / "attachments").resolve()) if (path / "attachments").exists() else str(path)

        # Ensure runtime directory exists
        Path(runtime_dir).mkdir(parents=True, exist_ok=True)

        return cls(
            repo_id=repo_id,
            repo_root=str(path),
            repo_fingerprint=fingerprint,
            runtime_dir=runtime_dir,
            runtime_db_path=runtime_db_path,
            attachment_root=attachment_root,
            source="explicit_override",
        )

    @staticmethod
    def _compute_fingerprint(path: Path) -> str:
        """Compute unique fingerprint for repository."""
        import hashlib
        import time

        # Use path and timestamp for basic fingerprinting
        path_str = str(path.absolute())
        timestamp = str(int(time.time()))
        combined = f"{path_str}:{timestamp}"

        return hashlib.md5(combined.encode()).hexdigest()

    def validate(self) -> bool:
        """Validate that the repository exists and runtime directory is accessible."""
        if not self.repo_root:
            return False

        try:
            path = Path(self.repo_root)
            if not path.exists():
                return False

            runtime_path = Path(self.runtime_dir)
            return runtime_path.exists()
        except Exception:
            return False

    def to_dict(self) -> dict[str, Any]:
        """Convert context to dictionary for serialization."""
        return {
            "repo_id": self.repo_id,
            "repo_root": self.repo_root,
            "repo_fingerprint": self.repo_fingerprint,
            "runtime_dir": self.runtime_dir,
            "runtime_db_path": self.runtime_db_path,
            "attachment_root": self.attachment_root,
            "source": self.source,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RepoContext":
        """Create context from dictionary."""
        return cls(**data)