-- Privacy Database Schema
-- 用于存储账号、凭证、会话、订阅、配额等隐私数据
-- 位置: {项目根}/res/db/privacy.db

-- 启用外键约束
PRAGMA foreign_keys = ON;

-- 启用 WAL 模式
PRAGMA journal_mode = WAL;

-- 设置同步模式
PRAGMA synchronous = NORMAL;

-- 1. Schema Meta Table
CREATE TABLE IF NOT EXISTS schema_meta (
    schema_name TEXT PRIMARY KEY,
    schema_version INTEGER NOT NULL,
    app_version TEXT NOT NULL,
    applied_at TEXT NOT NULL,
    notes TEXT
);

-- 2. Accounts Table
CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    account_handle TEXT,
    author_name TEXT,
    primary_login_method TEXT,
    is_default INTEGER NOT NULL DEFAULT 0,
    priority_code TEXT NOT NULL DEFAULT 'normal',
    status TEXT NOT NULL DEFAULT 'offline',
    template_id TEXT,
    account_config_json TEXT,
    advanced_json TEXT,
    tags_json TEXT,
    quota_group_id TEXT,
    last_login_at TEXT,
    last_sync_at TEXT,
    last_publish_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK(json_valid(account_config_json) OR account_config_json IS NULL),
    CHECK(json_valid(advanced_json) OR advanced_json IS NULL),
    CHECK(json_valid(tags_json) OR tags_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_accounts_plugin_default ON accounts(plugin_id, is_default);
CREATE INDEX IF NOT EXISTS idx_accounts_platform_status ON accounts(platform_id, status);
CREATE INDEX IF NOT EXISTS idx_accounts_quota_group ON accounts(quota_group_id);

-- 3. Account Login Methods Table
CREATE TABLE IF NOT EXISTS account_login_methods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id TEXT NOT NULL,
    login_method TEXT NOT NULL,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    config_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE,
    CHECK(json_valid(config_json) OR config_json IS NULL)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_account_login_methods_unique ON account_login_methods(account_id, login_method);

-- 4. Account Credentials Table
CREATE TABLE IF NOT EXISTS account_credentials (
    credential_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    credential_type TEXT NOT NULL,
    encrypted_payload BLOB NOT NULL,
    encryption_scheme TEXT NOT NULL,
    key_version INTEGER NOT NULL DEFAULT 1,
    masked_summary TEXT,
    expires_at TEXT,
    is_primary INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_credentials_account_type ON account_credentials(account_id, credential_type, is_primary);

-- 5. Account Sessions Table
CREATE TABLE IF NOT EXISTS account_sessions (
    session_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    session_type TEXT NOT NULL,
    encrypted_payload BLOB NOT NULL,
    encryption_scheme TEXT NOT NULL,
    key_version INTEGER NOT NULL DEFAULT 1,
    summary_json TEXT,
    expires_at TEXT,
    last_validated_at TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE,
    CHECK(json_valid(summary_json) OR summary_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_account_sessions_account ON account_sessions(account_id);
CREATE INDEX IF NOT EXISTS idx_account_sessions_status ON account_sessions(status);

-- 6. Subscriptions Table
CREATE TABLE IF NOT EXISTS subscriptions (
    subscription_id TEXT PRIMARY KEY,
    subscription_name TEXT NOT NULL,
    plan_code TEXT NOT NULL,
    provider TEXT NOT NULL,
    provider_order_id TEXT,
    owner_type TEXT NOT NULL DEFAULT 'team',
    owner_id TEXT,
    quota_type TEXT NOT NULL,
    total_quota INTEGER NOT NULL,
    used_quota INTEGER NOT NULL DEFAULT 0,
    remaining_quota INTEGER NOT NULL,
    daily_quota INTEGER NOT NULL DEFAULT 0,
    period_unit TEXT,
    started_at TEXT NOT NULL,
    expires_at TEXT,
    auto_renew INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    is_valid INTEGER NOT NULL DEFAULT 1,
    invalidated_at TEXT,
    meta_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK(json_valid(meta_json) OR meta_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status);
CREATE INDEX IF NOT EXISTS idx_subscriptions_expires_at ON subscriptions(expires_at);
CREATE INDEX IF NOT EXISTS idx_subscriptions_is_valid ON subscriptions(is_valid);

-- 7. Quota Groups Table
CREATE TABLE IF NOT EXISTS quota_groups (
    group_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    subscription_id TEXT,
    quota_type TEXT NOT NULL,
    quota_limit_enabled INTEGER NOT NULL DEFAULT 1,
    daily_limit INTEGER NOT NULL DEFAULT 0,
    weekly_limit INTEGER NOT NULL DEFAULT 0,
    monthly_limit INTEGER NOT NULL DEFAULT 0,
    warning_threshold_percent INTEGER NOT NULL DEFAULT 80,
    allocation_strategy TEXT NOT NULL DEFAULT 'manual',
    notify_channels_json TEXT,
    valid_from TEXT,
    valid_to TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    meta_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK(json_valid(notify_channels_json) OR notify_channels_json IS NULL),
    CHECK(json_valid(meta_json) OR meta_json IS NULL),
    FOREIGN KEY (subscription_id) REFERENCES subscriptions(subscription_id)
);

CREATE INDEX IF NOT EXISTS idx_quota_groups_status ON quota_groups(status);
CREATE INDEX IF NOT EXISTS idx_quota_groups_subscription ON quota_groups(subscription_id);

-- 8. Quota Group Accounts Table
CREATE TABLE IF NOT EXISTS quota_group_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    role_code TEXT NOT NULL DEFAULT 'member',
    is_primary INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (group_id) REFERENCES quota_groups(group_id) ON DELETE CASCADE,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_quota_group_accounts_unique ON quota_group_accounts(group_id, account_id);
CREATE INDEX IF NOT EXISTS idx_quota_group_accounts_account ON quota_group_accounts(account_id);

-- 9. Quota Usage Ledgers Table
CREATE TABLE IF NOT EXISTS quota_usage_ledgers (
    ledger_id TEXT PRIMARY KEY,
    subscription_id TEXT NOT NULL,
    group_id TEXT,
    account_id TEXT,
    repo_fingerprint TEXT NOT NULL,
    task_id TEXT,
    record_id TEXT,
    usage_type TEXT NOT NULL,
    delta INTEGER NOT NULL,
    balance_after INTEGER,
    occurred_at TEXT NOT NULL,
    detail_json TEXT,
    FOREIGN KEY (subscription_id) REFERENCES subscriptions(subscription_id),
    FOREIGN KEY (group_id) REFERENCES quota_groups(group_id),
    FOREIGN KEY (account_id) REFERENCES accounts(account_id),
    CHECK(json_valid(detail_json) OR detail_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_quota_usage_ledgers_subscription ON quota_usage_ledgers(subscription_id);
CREATE INDEX IF NOT EXISTS idx_quota_usage_ledgers_group ON quota_usage_ledgers(group_id);
CREATE INDEX IF NOT EXISTS idx_quota_usage_ledgers_account ON quota_usage_ledgers(account_id);
CREATE INDEX IF NOT EXISTS idx_quota_usage_ledgers_occurred_at ON quota_usage_ledgers(occurred_at);

-- 10. Secret Entries Table
CREATE TABLE IF NOT EXISTS secret_entries (
    secret_id TEXT PRIMARY KEY,
    secret_scope TEXT NOT NULL,
    secret_key TEXT NOT NULL,
    plugin_id TEXT,
    account_id TEXT,
    encrypted_payload BLOB NOT NULL,
    encryption_scheme TEXT NOT NULL,
    key_version INTEGER NOT NULL DEFAULT 1,
    masked_summary TEXT,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_secret_entries_scope_key ON secret_entries(secret_scope, secret_key);
CREATE INDEX IF NOT EXISTS idx_secret_entries_plugin ON secret_entries(plugin_id);
CREATE INDEX IF NOT EXISTS idx_secret_entries_account ON secret_entries(account_id);

-- 11. System Audit Logs Table
CREATE TABLE IF NOT EXISTS system_audit_logs (
    log_id TEXT PRIMARY KEY,
    action_code TEXT NOT NULL,
    actor_type TEXT NOT NULL DEFAULT 'user',
    actor_id TEXT,
    target_type TEXT NOT NULL,
    target_id TEXT,
    result_status TEXT NOT NULL,
    detail_json TEXT,
    created_at TEXT NOT NULL,
    CHECK(json_valid(detail_json) OR detail_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_system_audit_logs_created_at ON system_audit_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_system_audit_logs_target ON system_audit_logs(target_type, target_id);

-- 12. Backup Records Table
CREATE TABLE IF NOT EXISTS backup_records (
    backup_id TEXT PRIMARY KEY,
    backup_type TEXT NOT NULL,
    file_path TEXT NOT NULL,
    checksum TEXT,
    size_bytes INTEGER,
    source_scope TEXT NOT NULL,
    source_repo_fingerprint TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    restored_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_backup_records_created_at ON backup_records(created_at);
CREATE INDEX IF NOT EXISTS idx_backup_records_status ON backup_records(status);

-- Initialize Schema Meta
INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
VALUES ('privacy', 1, '0.1.0', datetime('now'), 'Initial privacy database schema');
