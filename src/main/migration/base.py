"""Base migration utilities and context management."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable
import json

from src.main.infra.db import SQLiteDatabase
from src.main.config.schema import get_resource_root, get_project_root


class MigrationPhase(Enum):
    """Migration execution phases."""
    CP_0_BRIDGE_BEFORE = "CP-0: 桥接前"
    CP_1_BRIDGE_ACTIVE = "CP-1: 桥接期"
    CP_2_CUTOVER_OBSERVED = "CP-2: cutover后观察期"


class MigrationStatus(Enum):
    """Migration execution status."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass
class MigrationResult:
    """Result of a single migration operation."""
    success: bool
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Convert result to dictionary for JSON serialization."""
        return {
            "success": self.success,
            "message": self.message,
            "details": self.details,
            "error": self.error,
            "timestamp": self.timestamp
        }


@dataclass
class MigrationReport:
    """Comprehensive migration report."""
    phase: MigrationPhase
    status: MigrationStatus
    timestamp: str
    results: dict[str, MigrationResult] = field(default_factory=dict)
    unhandled_fields: list[str] = field(default_factory=list)
    default_account_normalizations: dict[str, Any] = field(default_factory=dict)
    credential_classifications: dict[str, Any] = field(default_factory=dict)
    task_drain_confirmation: dict[str, Any] = field(default_factory=dict)
    cutover_status: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "phase": self.phase.value,
            "status": self.status.value,
            "timestamp": self.timestamp,
            "results": {k: {
                "success": v.success,
                "message": v.message,
                "details": v.details,
                "error": v.error,
                "timestamp": v.timestamp
            } for k, v in self.results.items()},
            "unhandled_fields": self.unhandled_fields,
            "default_account_normalizations": self.default_account_normalizations,
            "credential_classifications": self.credential_classifications,
            "task_drain_confirmation": self.task_drain_confirmation,
            "cutover_status": self.cutover_status,
            "warnings": self.warnings
        }

    def save(self, file_path: Path) -> None:
        """Save report to file."""
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)


@dataclass
class MigrationContext:
    """Context for migration operations."""
    root_path: Path
    resource_root: Path
    privacy_db: SQLiteDatabase | None = None
    system_runtime_db: SQLiteDatabase | None = None
    runtime_db: SQLiteDatabase | None = None
    migration_dir: Path = field(init=False)
    metadata_dir: Path = field(init=False)

    def __post_init__(self):
        self.migration_dir = self.root_path / "res" / "metadata" / "migration"
        self.metadata_dir = self.root_path / "res" / "metadata"

    @classmethod
    def create(cls, root_path: Path | None = None) -> "MigrationContext":
        """Create migration context from project root."""
        root = get_project_root(root_path)
        resource_root = get_resource_root(root)
        return cls(root_path=root, resource_root=resource_root)


class BaseMigrator(ABC):
    """Base class for migration operations."""

    def __init__(self, context: MigrationContext, dry_run: bool = False) -> None:
        self.context = context
        self.dry_run = dry_run
        self._report: MigrationReport | None = None

    @abstractmethod
    def migrate(self) -> MigrationResult:
        """Execute the migration."""
        pass

    @abstractmethod
    def rollback(self) -> MigrationResult:
        """Rollback the migration."""
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get migrator name."""
        pass

    def get_report(self) -> MigrationReport | None:
        """Get migration report if available."""
        return self._report

    def _create_report(
        self,
        phase: MigrationPhase,
        status: MigrationStatus,
        results: dict[str, MigrationResult] | None = None,
        **kwargs
    ) -> MigrationReport:
        """Create migration report."""
        return MigrationReport(
            phase=phase,
            status=status,
            timestamp=datetime.now(timezone.utc).isoformat(),
            results=results or {},
            **kwargs
        )


class CutoverManager:
    """Manage cutover state and validation."""

    CUTOVER_STATE_FILE = "cutover_state.json"

    def __init__(self, context: MigrationContext) -> None:
        self.context = context
        self.state_file = self.context.metadata_dir / self.CUTOVER_STATE_FILE
        self._state: dict[str, Any] = {}
        self._load_state()

    def _load_state(self) -> None:
        """Load cutover state from file."""
        if self.state_file.exists():
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    self._state = json.load(f)
            except (json.JSONDecodeError, ValueError):
                # Handle corrupted state file gracefully
                self._state = {
                    "phase": MigrationPhase.CP_0_BRIDGE_BEFORE.value,
                    "cutover_performed": False,
                    "cutover_timestamp": None,
                    "cutover_reason": None,
                    "validation_results": {},
                    "corrupted": True
                }
        else:
            self._state = {
                "phase": MigrationPhase.CP_0_BRIDGE_BEFORE.value,
                "cutover_performed": False,
                "cutover_timestamp": None,
                "cutover_reason": None,
                "validation_results": {}
            }

    def _save_state(self) -> None:
        """Save cutover state to file."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self._state, f, ensure_ascii=False, indent=2)

    def get_phase(self) -> MigrationPhase:
        """Get current migration phase."""
        return MigrationPhase(self._state["phase"])

    def set_phase(self, phase: MigrationPhase) -> None:
        """Set migration phase."""
        self._state["phase"] = phase.value
        self._save_state()

    def is_cutover_performed(self) -> bool:
        """Check if cutover has been performed."""
        return self._state.get("cutover_performed", False)

    def perform_cutover(
        self,
        reason: str,
        validator: Callable[[], bool] | None = None
    ) -> dict[str, Any]:
        """Perform cutover operation."""
        if validator and not validator():
            raise RuntimeError("Cutover validation failed")

        self._state["cutover_performed"] = True
        self._state["cutover_timestamp"] = datetime.now(timezone.utc).isoformat()
        self._state["cutover_reason"] = reason
        self._state["phase"] = MigrationPhase.CP_2_CUTOVER_OBSERVED.value
        self._save_state()

        return {
            "status": "success",
            "timestamp": self._state["cutover_timestamp"],
            "reason": reason
        }

    def rollback_cutover(self, reason: str) -> dict[str, Any]:
        """Rollback cutover operation."""
        if not self._state.get("cutover_performed", False):
            raise RuntimeError("No cutover to rollback")

        self._state["cutover_performed"] = False
        self._state["cutover_timestamp"] = None
        self._state["phase"] = MigrationPhase.CP_1_BRIDGE_ACTIVE.value
        self._save_state()

        return {
            "status": "success",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "reason": reason
        }

    def add_validation_result(self, check_name: str, passed: bool, details: dict[str, Any] | None = None) -> None:
        """Add validation result."""
        self._state.setdefault("validation_results", {})[check_name] = {
            "passed": passed,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        self._save_state()

    def get_validation_results(self) -> dict[str, Any]:
        """Get all validation results."""
        return self._state.get("validation_results", {})

    def validate_cutover_prerequisites(self) -> tuple[bool, list[str]]:
        """Validate cutover prerequisites."""
        warnings = []
        passed = True

        # Check 1: Privacy DB initialized
        if self.context.privacy_db is None:
            passed = False
            warnings.append("Privacy database not initialized")

        # Check 2: System runtime DB initialized
        if self.context.system_runtime_db is None:
            passed = False
            warnings.append("System runtime database not initialized")

        # Check 3: Runtime DB initialized
        if self.context.runtime_db is None:
            passed = False
            warnings.append("Runtime database not initialized")

        # Check 4: Config files exist
        config_dir = self.context.root_path / "res" / "config"
        if not config_dir.exists():
            passed = False
            warnings.append("Config directory does not exist")

        return passed, warnings


__all__ = [
    "MigrationPhase",
    "MigrationStatus",
    "MigrationResult",
    "MigrationReport",
    "MigrationContext",
    "BaseMigrator",
    "CutoverManager",
]
