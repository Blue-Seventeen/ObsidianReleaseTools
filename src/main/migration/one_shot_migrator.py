"""One-shot migrator that coordinates all migrations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from src.main.infra.db import SQLiteDatabase
from src.main.migration.accounts_migrator import AccountsMigrator
from src.main.migration.base import (
    BaseMigrator,
    CutoverManager,
    MigrationPhase,
    MigrationResult,
    MigrationReport,
    MigrationStatus,
    MigrationContext,
)
from src.main.migration.publish_migrator import PublishMigrator
from src.main.migration.repo_selector_migrator import RepoSelectorMigrator
from src.main.migration.runtime_path_migrator import RuntimePathMigrator


class OneShotMigrator(BaseMigrator):
    """Coordinator for all migration operations."""

    def __init__(self, context: MigrationContext, dry_run: bool = False) -> None:
        super().__init__(context, dry_run)
        self.cutover_manager = CutoverManager(context)
        self.migrators = {
            "runtime_path": RuntimePathMigrator(context, dry_run),
            "accounts": AccountsMigrator(context, dry_run),
            "publish": PublishMigrator(context, dry_run),
            "repo_selector": RepoSelectorMigrator(context, dry_run),
        }
        self.report: MigrationReport | None = None

    def get_name(self) -> str:
        return "OneShotMigrator"

    def migrate(self) -> MigrationResult:
        """Execute all migrations in order."""
        try:
            # Initialize report
            self.report = self._create_report(
                phase=self.cutover_manager.get_phase(),
                status=MigrationStatus.IN_PROGRESS
            )

            # Migration order:
            # 1. Runtime Path Migration
            # 2. Repository Selector Migration
            # 3. Accounts Migration
            # 4. Publish Migration

            # 1. Runtime Path Migration
            self._log_migration_start("runtime_path")
            runtime_result = self.migrators["runtime_path"].migrate()
            self._add_migration_result("runtime_path", runtime_result)

            if not runtime_result.success:
                self.report.status = MigrationStatus.FAILED
                return MigrationResult(
                    success=False,
                    message="Migration failed at runtime_path step",
                    error="Runtime path migration failed",
                    details=self.report.__dict__
                )

            # 2. Repository Selector Migration
            self._log_migration_start("repo_selector")
            repo_result = self.migrators["repo_selector"].migrate()
            self._add_migration_result("repo_selector", repo_result)

            if not repo_result.success:
                self.report.status = MigrationStatus.FAILED
                return MigrationResult(
                    success=False,
                    message="Migration failed at repo_selector step",
                    error="Repository selector migration failed",
                    details=self.report.__dict__
                )

            # 3. Accounts Migration
            self._log_migration_start("accounts")
            accounts_result = self.migrators["accounts"].migrate()
            self._add_migration_result("accounts", accounts_result)

            if not accounts_result.success:
                self.report.status = MigrationStatus.FAILED
                return MigrationResult(
                    success=False,
                    message="Migration failed at accounts step",
                    error="Accounts migration failed",
                    details=self.report.__dict__
                )

            # Update report with account-specific data
            self._update_report_with_accounts_data()

            # 4. Publish Migration
            self._log_migration_start("publish")
            publish_result = self.migrators["publish"].migrate()
            self._add_migration_result("publish", publish_result)

            if not publish_result.success:
                self.report.status = MigrationStatus.FAILED
                return MigrationResult(
                    success=False,
                    message="Migration failed at publish step",
                    error="Publish migration failed",
                    details=self.report.__dict__
                )

            # Update report with publish-specific data
            self._update_report_with_publish_data()

            # Update validation results
            self._update_validation_results()

            # Update phase to CP-1 if not already
            if self.cutover_manager.get_phase() == MigrationPhase.CP_0_BRIDGE_BEFORE:
                self.cutover_manager.set_phase(MigrationPhase.CP_1_BRIDGE_ACTIVE)

            # Save final report
            self.report.status = MigrationStatus.COMPLETED
            if not self.dry_run:
                self._save_final_report()

            return MigrationResult(
                success=True,
                message="All migrations completed successfully",
                details={
                    "phase": self.report.phase.value,
                    "status": self.report.status.value,
                    "dry_run": self.dry_run,
                    "report_file": str(self.context.migration_dir / "migration_report.latest.json") if not self.dry_run else None
                }
            )

        except Exception as e:
            if self.report:
                self.report.status = MigrationStatus.FAILED
            return MigrationResult(
                success=False,
                message=f"One-shot migration failed: {str(e)}",
                error=str(e),
                details=self.report.to_dict() if self.report else {}
            )

    def rollback(self) -> MigrationResult:
        """Rollback all migrations in reverse order."""
        try:
            # Initialize rollback report
            rollback_report = self._create_report(
                phase=self.cutover_manager.get_phase(),
                status=MigrationStatus.IN_PROGRESS
            )

            # Rollback order (reverse of migration order):
            # 4. Publish Migration
            # 3. Accounts Migration
            # 2. Repository Selector Migration
            # 1. Runtime Path Migration

            # 4. Publish Migration rollback
            self._log_migration_start("publish_rollback")
            publish_result = self.migrators["publish"].rollback()
            self._add_migration_result("publish_rollback", publish_result, rollback_report)

            # 3. Accounts Migration rollback
            self._log_migration_start("accounts_rollback")
            accounts_result = self.migrators["accounts"].rollback()
            self._add_migration_result("accounts_rollback", accounts_result, rollback_report)

            # 2. Repository Selector Migration rollback
            self._log_migration_start("repo_selector_rollback")
            repo_result = self.migrators["repo_selector"].rollback()
            self._add_migration_result("repo_selector_rollback", repo_result, rollback_report)

            # 1. Runtime Path Migration rollback
            self._log_migration_start("runtime_path_rollback")
            runtime_result = self.migrators["runtime_path"].rollback()
            self._add_migration_result("runtime_path_rollback", runtime_result, rollback_report)

            # Save rollback report
            rollback_report.status = MigrationStatus.COMPLETED
            rollback_file = self.context.migration_dir / "migration_rollback_report.json"
            rollback_report.save(rollback_file)

            return MigrationResult(
                success=True,
                message="All migrations rolled back successfully",
                details={
                    "rollback_file": str(rollback_file),
                    "dry_run": self.dry_run
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Rollback failed: {str(e)}",
                error=str(e)
            )

    def perform_cutover(
        self,
        reason: str,
        validator: Callable[[], bool] | None = None
    ) -> MigrationResult:
        """Perform cutover operation."""
        try:
            # Validate cutover prerequisites
            passed, warnings = self.cutover_manager.validate_cutover_prerequisites()

            if not passed:
                error_msg = "Cutover validation failed:\n" + "\n".join(warnings)
                return MigrationResult(
                    success=False,
                    message=error_msg,
                    details={"warnings": warnings}
                )

            # Task drain confirmation
            publish_migrator = self.migrators["publish"]
            drain_result = publish_migrator.drain_tasks()

            if not drain_result.success:
                return MigrationResult(
                    success=False,
                    message=f"Task drain failed: {drain_result.message}",
                    error=drain_result.error,
                    details=drain_result.details
                )

            # Update publish report with drain result
            if self.report:
                self.report.task_drain_confirmation = drain_result.details
                self.report.warnings.extend(warnings)

            # Execute cutover
            cutover_result = self.cutover_manager.perform_cutover(
                reason=reason,
                validator=validator
            )

            # Update report with cutover status
            if self.report:
                self.report.cutover_status = {
                    "performed": True,
                    "timestamp": cutover_result.get("timestamp"),
                    "reason": reason
                }

            # Save final report
            if not self.dry_run and self.report:
                self._save_final_report()

            return MigrationResult(
                success=True,
                message="Cutover performed successfully",
                details={
                    "cutover_timestamp": cutover_result.get("timestamp"),
                    "reason": reason,
                    "warnings": warnings,
                    "dry_run": self.dry_run
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Cutover failed: {str(e)}",
                error=str(e)
            )

    def dry_run_check(self) -> MigrationResult:
        """Perform dry-run check of all migrations."""
        try:
            # Create dry-run context
            original_dry_run = self.dry_run
            self.dry_run = True

            # Perform migrations in dry-run mode
            results = {}
            for name, migrator in self.migrators.items():
                result = migrator.migrate()
                results[name] = result

            self.dry_run = original_dry_run

            # Analyze results
            all_passed = all(result.success for result in results.values())
            warnings = []
            for name, result in results.items():
                if not result.success:
                    warnings.append(f"{name}: {result.message}")
                if result.details:
                    warnings.extend(f"{name}: {k}={v}" for k, v in result.details.items())

            # Convert MigrationResult objects to dictionaries for JSON serialization
            migrations_dict = {name: result.to_dict() for name, result in results.items()}

            return MigrationResult(
                success=all_passed,
                message="Dry-run check completed",
                details={
                    "migrations": migrations_dict,
                    "warnings": warnings if not all_passed else [],
                    "all_passed": all_passed
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Dry-run check failed: {str(e)}",
                error=str(e)
            )

    def _log_migration_start(self, step_name: str) -> None:
        """Log migration start."""
        if self.report:
            self.report.warnings.append(f"Starting {step_name} migration...")

    def _add_migration_result(
        self,
        step_name: str,
        result: MigrationResult,
        report: MigrationReport | None = None
    ) -> None:
        """Add migration result to report."""
        target_report = report or self.report
        if target_report:
            target_report.results[step_name] = result
            if result.error:
                target_report.warnings.append(f"{step_name}: {result.error}")

    def _update_report_with_accounts_data(self) -> None:
        """Update report with accounts migration data."""
        if not self.report:
            return

        accounts_migrator = self.migrators["accounts"]
        accounts_migrator._verify_migration()  # Ensure stats are updated

        self.report.unhandled_fields = accounts_migrator.stats.unhandled_fields

        # Handle both dict format and list format for default_account_normalizations
        norm_data = accounts_migrator.stats.default_account_normalizations
        if isinstance(norm_data, dict):
            # Already in dict format {plugin_id: [normalizations]}
            self.report.default_account_normalizations = norm_data
        elif isinstance(norm_data, list):
            # Convert list of normalizations to dict format
            self.report.default_account_normalizations = {
                norm["plugin_id"]: norm for norm in norm_data if isinstance(norm, dict) and "plugin_id" in norm
            }
        else:
            self.report.default_account_normalizations = {}

        self.report.credential_classifications = accounts_migrator.stats.credential_classifications

    def _update_report_with_publish_data(self) -> None:
        """Update report with publish migration data."""
        if not self.report:
            return

        publish_migrator = self.migrators["publish"]
        if hasattr(publish_migrator, 'report'):
            self.report.warnings.extend(publish_migrator.report.warnings)

    def _update_validation_results(self) -> None:
        """Update validation results in cutover manager."""
        # Runtime path validation
        runtime_migrator = self.migrators["runtime_path"]
        self.cutover_manager.add_validation_result(
            "runtime_path_migrated",
            runtime_migrator.is_legacy_path_active(),
            {"legacy_path_present": runtime_migrator.get_legacy_runtime_path() is not None}
        )

        # Repository selector validation
        repo_migrator = self.migrators["repo_selector"]
        passed, warnings = repo_migrator.validate_shared_context()
        self.cutover_manager.add_validation_result(
            "repo_selector_migrated",
            passed,
            {"warnings": warnings}
        )

        # Accounts validation
        accounts_migrator = self.migrators["accounts"]
        self.cutover_manager.add_validation_result(
            "accounts_migrated",
            accounts_migrator.stats.migrated_accounts > 0,
            {
                "migrated_count": accounts_migrator.stats.migrated_accounts,
                "total_count": accounts_migrator.stats.total_accounts
            }
        )

        # Publish validation
        publish_migrator = self.migrators["publish"]
        self.cutover_manager.add_validation_result(
            "publish_migrated",
            publish_migrator.report.migrated_tasks > 0,
            {
                "migrated_tasks": publish_migrator.report.migrated_tasks,
                "total_tasks": publish_migrator.report.total_tasks
            }
        )

    def _save_final_report(self) -> None:
        """Save final migration report."""
        if not self.report:
            return

        self.report.timestamp = datetime.now(timezone.utc).isoformat()

        # Save latest report
        latest_file = self.context.migration_dir / "migration_report.latest.json"
        self.report.save(latest_file)

        # Save timestamped report
        timestamp_file = self.context.migration_dir / f"migration_report.{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        self.report.save(timestamp_file)

    def _create_report(
        self,
        phase: MigrationPhase,
        status: MigrationStatus,
        results: dict[str, MigrationResult] | None = None
    ) -> MigrationReport:
        """Create migration report."""
        return MigrationReport(
            phase=phase,
            status=status,
            timestamp=datetime.now(timezone.utc).isoformat(),
            results=results or {},
            unhandled_fields=[],
            default_account_normalizations={},
            credential_classifications={},
            task_drain_confirmation={},
            cutover_status={},
            warnings=[]
        )

    def get_migration_summary(self) -> dict[str, Any]:
        """Get migration summary."""
        summary = {
            "phase": self.cutover_manager.get_phase().value,
            "cutover_performed": self.cutover_manager.is_cutover_performed(),
            "migrations": {},
            "validation_results": self.cutover_manager.get_validation_results()
        }

        # Get individual migration summaries
        for name, migrator in self.migrators.items():
            report = migrator.get_report()
            summary["migrations"][name] = {
                "name": migrator.get_name(),
                "has_report": report is not None,
                "report": report.to_dict() if report else None
            }

        return summary

    def generate_migration_plan(self) -> dict[str, Any]:
        """Generate migration plan with steps and dependencies."""
        return {
            "order": [
                {"step": "runtime_path", "description": "Migrate runtime path to target storage structure"},
                {"step": "repo_selector", "description": "Migrate repository selector to shared context"},
                {"step": "accounts", "description": "Migrate accounts from JSON to privacy database"},
                {"step": "publish", "description": "Migrate publish data from memory to persistent storage"},
                {"step": "cutover", "description": "Perform cutover and switch to target storage"}
            ],
            "validation_steps": [
                "dry_run_check",
                "validation_prerequisites",
                "task_drain",
                "cutover_execution"
            ],
            "rollback_order": [
                "publish_rollback",
                "accounts_rollback",
                "repo_selector_rollback",
                "runtime_path_rollback"
            ]
        }


__all__ = ["OneShotMigrator"]
