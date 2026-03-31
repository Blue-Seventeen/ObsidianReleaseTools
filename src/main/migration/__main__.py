"""Migration CLI for executing migration operations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.main.migration.base import MigrationContext
from src.main.migration.one_shot_migrator import OneShotMigrator
from src.main.migration.utils import MigrationReporter, MigrationValidator


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Execute migration operations")

    parser.add_argument(
        "--root",
        type=Path,
        help="Project root path"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform dry-run without making changes"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose output"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Dry run command
    dry_run_parser = subparsers.add_parser("dry-run", help="Perform dry-run check")

    # Migrate command
    migrate_parser = subparsers.add_parser("migrate", help="Execute all migrations")

    # Cutover command
    cutover_parser = subparsers.add_parser("cutover", help="Perform cutover")
    cutover_parser.add_argument(
        "--reason",
        required=True,
        help="Reason for cutover"
    )

    # Rollback command
    rollback_parser = subparsers.add_parser("rollback", help="Rollback all migrations")

    # Status command
    status_parser = subparsers.add_parser("status", help="Check migration status")

    # Generate report command
    report_parser = subparsers.add_parser("report", help="Generate migration report")
    report_parser.add_argument(
        "--output",
        type=Path,
        help="Output directory for report"
    )

    return parser.parse_args()


def main():
    """Main CLI entry point."""
    args = parse_args()

    # Create migration context
    context = MigrationContext.create(args.root)

    print(f"Migration context:")
    print(f"  Root path: {context.root_path}")
    print(f"  Resource root: {context.resource_root}")
    print()

    if args.verbose:
        print(f"Dry run: {args.dry_run}")
        print(f"Command: {args.command}")
        print()

    # Initialize one-shot migrator
    migrator = OneShotMigrator(context, dry_run=args.dry_run)

    if args.command == "dry-run":
        print("Running dry-run check...")
        result = migrator.dry_run_check()

        print(f"Result: {'PASS' if result.success else 'FAIL'}")
        if result.message:
            print(f"Message: {result.message}")
        if result.details:
            print(f"Details: {json.dumps(result.details, indent=2)}")

    elif args.command == "migrate":
        print("Executing migration...")
        result = migrator.migrate()

        print(f"Result: {'SUCCESS' if result.success else 'FAILED'}")
        if result.message:
            print(f"Message: {result.message}")
        if result.error:
            print(f"Error: {result.error}")
        if result.details:
            print(f"Details: {json.dumps(result.details, indent=2)}")

    elif args.command == "cutover":
        print("Performing cutover...")
        result = migrator.perform_cutover(args.reason)

        print(f"Result: {'SUCCESS' if result.success else 'FAILED'}")
        if result.message:
            print(f"Message: {result.message}")
        if result.error:
            print(f"Error: {result.error}")
        if result.details:
            print(f"Details: {json.dumps(result.details, indent=2)}")

    elif args.command == "rollback":
        print("Rolling back migration...")
        result = migrator.rollback()

        print(f"Result: {'SUCCESS' if result.success else 'FAILED'}")
        if result.message:
            print(f"Message: {result.message}")
        if result.error:
            print(f"Error: {result.error}")
        if result.details:
            print(f"Details: {json.dumps(result.details, indent=2)}")

    elif args.command == "status":
        print("Checking migration status...")

        # Get migration phase
        from src.main.migration.base import CutoverManager
        cutover_manager = CutoverManager(context)
        phase = cutover_manager.get_phase()

        print(f"Current phase: {phase.value}")
        print(f"Cutover performed: {cutover_manager.is_cutover_performed()}")

        # Get migration summary
        summary = migrator.get_migration_summary()
        print("\nMigration Summary:")
        for name, info in summary["migrations"].items():
            print(f"  {name}: {'HAS_REPORT' if info['has_report'] else 'NO_REPORT'}")

    elif args.command == "report":
        print("Generating migration report...")

        # Generate summary
        summary = MigrationReporter.generate_migration_summary(context)

        # Save report
        output_dir = args.output or context.migration_dir
        report_path = MigrationReporter.save_migration_report(
            migrator.report,
            output_dir
        ) if migrator.report else output_dir / "summary_report.json"

        # Save summary
        if not args.dry_run:
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            print(f"Report saved to: {report_path}")

        # Print summary
        print("\nMigration Summary:")
        print(json.dumps(summary, indent=2))

        # Print warnings if any
        if summary.get("warnings"):
            print("\nWarnings:")
            for warning in summary["warnings"]:
                print(f"  - {warning}")


if __name__ == "__main__":
    main()