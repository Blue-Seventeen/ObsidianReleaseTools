-- System Runtime Database Schema
-- 用于存储项目级共享运行数据，包括应用状态、插件管理等
-- 位置: {项目根}/res/db/system_runtime.db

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

-- 2. App Runtime State Table
CREATE TABLE IF NOT EXISTS app_runtime_state (
    service_name TEXT PRIMARY KEY,
    instance_id TEXT NOT NULL,
    status_code TEXT NOT NULL,
    status_reason TEXT,
    started_at TEXT NOT NULL,
    last_heartbeat_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 3. Installed Plugin Snapshots Table
CREATE TABLE IF NOT EXISTS installed_plugin_snapshots (
    plugin_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    platform_id TEXT,
    installed_version TEXT,
    source_type TEXT,
    install_root TEXT,
    entrypoint TEXT,
    status TEXT NOT NULL,
    capabilities_json TEXT,
    manifest_json TEXT,
    scanned_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK(json_valid(capabilities_json) OR capabilities_json IS NULL),
    CHECK(json_valid(manifest_json) OR manifest_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_installed_plugins_status ON installed_plugin_snapshots(status);
CREATE INDEX IF NOT EXISTS idx_installed_plugins_platform ON installed_plugin_snapshots(platform_id);
CREATE INDEX IF NOT EXISTS idx_installed_plugins_scanned_at ON installed_plugin_snapshots(scanned_at);

-- 4. Plugin Runtime Issues Table
CREATE TABLE IF NOT EXISTS plugin_runtime_issues (
    issue_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    issue_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    detail_json TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    resolved_at TEXT,
    FOREIGN KEY (plugin_id) REFERENCES installed_plugin_snapshots(plugin_id) ON DELETE CASCADE,
    CHECK(json_valid(detail_json) OR detail_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_plugin_issues_plugin ON plugin_runtime_issues(plugin_id);
CREATE INDEX IF NOT EXISTS idx_plugin_issues_active ON plugin_runtime_issues(is_active);
CREATE INDEX IF NOT EXISTS idx_plugin_issues_severity ON plugin_runtime_issues(severity);

-- 5. Plugin Market Snapshots Table
CREATE TABLE IF NOT EXISTS plugin_market_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    version TEXT NOT NULL,
    display_name TEXT NOT NULL,
    description TEXT,
    icon_key TEXT,
    theme_tone TEXT,
    badge_json TEXT,
    category_json TEXT,
    rating REAL,
    download_count INTEGER,
    homepage_url TEXT,
    package_url TEXT,
    is_latest INTEGER NOT NULL DEFAULT 1,
    checked_at TEXT NOT NULL,
    CHECK(json_valid(badge_json) OR badge_json IS NULL),
    CHECK(json_valid(category_json) OR category_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_plugin_market_plugin_latest ON plugin_market_snapshots(plugin_id, is_latest, checked_at);
CREATE INDEX IF NOT EXISTS idx_plugin_market_source ON plugin_market_snapshots(source_id);
CREATE INDEX IF NOT EXISTS idx_plugin_market_checked_at ON plugin_market_snapshots(checked_at);

-- 6. Plugin Update Checks Table
CREATE TABLE IF NOT EXISTS plugin_update_checks (
    check_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    installed_version TEXT,
    latest_version TEXT,
    has_update INTEGER NOT NULL DEFAULT 0,
    severity TEXT,
    status TEXT NOT NULL,
    detail_json TEXT,
    checked_at TEXT NOT NULL,
    FOREIGN KEY (plugin_id) REFERENCES installed_plugin_snapshots(plugin_id) ON DELETE CASCADE,
    CHECK(json_valid(detail_json) OR detail_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_plugin_update_checks_plugin ON plugin_update_checks(plugin_id);
CREATE INDEX IF NOT EXISTS idx_plugin_update_checks_has_update ON plugin_update_checks(has_update);
CREATE INDEX IF NOT EXISTS idx_plugin_update_checks_checked_at ON plugin_update_checks(checked_at);

-- 7. Plugin Operation Logs Table
CREATE TABLE IF NOT EXISTS plugin_operation_logs (
    log_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    operation_type TEXT NOT NULL,
    source_uri TEXT,
    result_status TEXT NOT NULL,
    payload_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (plugin_id) REFERENCES installed_plugin_snapshots(plugin_id) ON DELETE CASCADE,
    CHECK(json_valid(payload_json) OR payload_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_plugin_operation_logs_plugin ON plugin_operation_logs(plugin_id);
CREATE INDEX IF NOT EXISTS idx_plugin_operation_logs_type ON plugin_operation_logs(operation_type);
CREATE INDEX IF NOT EXISTS idx_plugin_operation_logs_created_at ON plugin_operation_logs(created_at);

-- Initialize Schema Meta
INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
VALUES ('system_runtime', 1, '0.1.0', datetime('now'), 'Initial system runtime database schema');
