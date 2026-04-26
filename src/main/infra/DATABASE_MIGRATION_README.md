# Database Schema and Migration Guide

## Overview

This document describes the three database schemas and their migration mechanisms for the Obsidian Release Tools platform.

## Database Types

### 1. Privacy Database (`privacy.db`)
- **Location**: `{project_root}/res/db/privacy.db`
- **Purpose**: Stores sensitive data including accounts, credentials, sessions, subscriptions, and quota information
- **Schema File**: `res/schema/privacy_db_schema.sql`
- **Initialization**: `initialize_privacy_db(db_path)`

### 2. System Runtime Database (`system_runtime.db`)
- **Location**: `{project_root}/res/db/system_runtime.db`
- **Purpose**: Stores project-level shared runtime data including application state, plugin management, and system-level operations
- **Schema File**: `res/schema/system_runtime_db_schema.sql`
- **Initialization**: `initialize_system_runtime_db(db_path)`

### 3. Repository Runtime Database (`runtime.db`)
- **Location**: `{repository_root}/.hack3rxPublisher/runtime.db`
- **Built-in draft fallback**: `{project_root}/res/vaults/platform_drafts/.hack3rxPublisher/runtime.db`
- **Purpose**: Stores repository-specific runtime data including articles, tasks, messages, and analytics
- **Schema File**: `res/schema/runtime_db_schema.sql`
- **Initialization**: `initialize_runtime_db(db_path)`

## Usage Examples

### Basic Initialization

```python
from src.main.infra import (
    initialize_privacy_db,
    initialize_system_runtime_db,
    initialize_runtime_db,
)

# Initialize privacy database
privacy_db = initialize_privacy_db("./res/db/privacy.db")

# Initialize system runtime database
system_db = initialize_system_runtime_db("./res/db/system_runtime.db")

# Initialize repository runtime database
runtime_db = initialize_runtime_db("./.hack3rxPublisher/runtime.db")
```

### Manual Migration Management

```python
from src.main.infra.migration import (
    DatabaseMigration,
    MigrationStep,
    create_migration_from_schema,
)
from src.main.infra import SQLiteDatabase

db = SQLiteDatabase("./my_database.db")
migration = create_migration_from_schema(db, "my_schema", "path/to/schema.sql")

# Add a migration step
step = MigrationStep(
    version=2,
    name="add_new_column",
    description="Add new column to existing table",
    up_sql="ALTER TABLE my_table ADD COLUMN new_column TEXT;",
)
migration.register_step(step)

# Apply pending migrations
migration.apply_migrations()

# Check current version
current_version = migration.get_current_version()
print(f"Current schema version: {current_version}")
```

### Schema Features

All schemas include:

- **Foreign Key Constraints**: Ensures referential integrity
- **WAL Mode**: For better concurrency and performance
- **NORMAL Sync Mode**: Balance between safety and performance
- **JSON Validation**: Validates JSON fields using SQLite's `json_valid` function
- **Proper Indexes**: Optimized for common query patterns
- **Schema Meta Table**: Tracks version and migration history

## Testing

Run database tests:

```bash
# All database migration tests
pytest src/test/unit/test_database_migration.py -v

# Database smoke tests
pytest src/test/unit/test_database_smoke.py -v

# All unit tests
pytest src/test/unit -v
```

## Migration Guidelines

1. **Always use `IF NOT EXISTS`**: Makes initialization idempotent
2. **Version your migrations**: Increment the version number for each change
3. **Test on fresh databases**: Ensure new schemas work from scratch
4. **Test on existing databases**: Ensure migrations don't break existing data
5. **Backup before migration**: Always backup databases before applying new migrations
6. **Use transactions**: Wrap migration SQL in transactions for atomicity

## Schema Versioning

Current schema versions:
- `privacy`: v1
- `system_runtime`: v1
- `runtime`: v1

When modifying schemas:
1. Create a new migration step with incremented version
2. Write both `up_sql` and optionally `down_sql` for rollback
3. Test thoroughly before deploying
4. Update this documentation

## Safety Features

- **Idempotent Initialization**: Can run multiple times without issues
- **Foreign Key Protection**: Prevents orphaned records
- **Transaction Safety**: All operations use proper transaction handling
- **Error Recovery**: Failed migrations won't leave databases in inconsistent state

## Common Issues and Solutions

### Foreign Key Errors
Ensure foreign key constraints are enabled:
```python
with db.transaction() as connection:
    connection.execute("PRAGMA foreign_keys = ON")
    # Your operations here
```

### Schema Already Exists
The migration system uses `IF NOT EXISTS` and `INSERT OR IGNORE`, making it safe to run multiple times.

### Path Resolution Issues
Use the provided initialization functions which handle path resolution automatically:
```python
from src.main.infra.migration import PRIVACY_SCHEMA_PATH
migration = create_migration_from_schema(db, "privacy", PRIVACY_SCHEMA_PATH)
```

## Performance Considerations

- **WAL Mode**: Enabled for better write performance
- **Indexes**: Created on frequently queried columns
- **Connection Pooling**: Handled by the SQLiteDatabase wrapper
- **Transaction Management**: Automatic commit/rollback for safety

## Future Enhancements

Potential improvements:
1. Automated rollback support with `down_sql`
2. Migration validation before application
3. Schema diff tools
4. Performance monitoring for slow migrations
5. Automated backup before migrations
