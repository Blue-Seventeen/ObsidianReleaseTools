-- System Runtime Database Schema
-- 用于存储项目级共享运行数据，包括应用状态、插件管理、插件安装安全策略、配置审计等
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

-- 8. Plugin Whitelist Table
-- 插件安装包白名单从旧 plugins.db 合并到 system_runtime.db。
CREATE TABLE IF NOT EXISTS plugin_whitelist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    md5_hash TEXT NOT NULL UNIQUE,
    plugin_id TEXT,
    plugin_name TEXT,
    version TEXT,
    source TEXT NOT NULL DEFAULT 'manual',
    status TEXT NOT NULL DEFAULT 'active',
    note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK(source IN ('manual', 'official', 'marketplace', 'git')),
    CHECK(status IN ('active', 'disabled', 'revoked'))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_plugin_whitelist_md5 ON plugin_whitelist(md5_hash);
CREATE INDEX IF NOT EXISTS idx_plugin_whitelist_plugin_id ON plugin_whitelist(plugin_id);
CREATE INDEX IF NOT EXISTS idx_plugin_whitelist_status ON plugin_whitelist(status);
CREATE INDEX IF NOT EXISTS idx_plugin_whitelist_source ON plugin_whitelist(source);

-- 9. Plugin Install Logs Table
-- 插件上传/安装历史从旧 plugins.db 合并到 system_runtime.db。
CREATE TABLE IF NOT EXISTS plugin_install_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plugin_id TEXT NOT NULL,
    plugin_name TEXT,
    version TEXT,
    md5_hash TEXT,
    install_type TEXT NOT NULL DEFAULT 'upload',
    status TEXT NOT NULL DEFAULT 'success',
    file_size_bytes INTEGER,
    error_message TEXT,
    installed_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_plugin_install_logs_plugin_id ON plugin_install_logs(plugin_id);
CREATE INDEX IF NOT EXISTS idx_plugin_install_logs_installed_at ON plugin_install_logs(installed_at);
CREATE INDEX IF NOT EXISTS idx_plugin_install_logs_md5 ON plugin_install_logs(md5_hash);

-- 10. Config Audit Log Table
-- 配置变更审计从旧 audit.db 合并到 system_runtime.db；普通运行日志仍写入 res/logs。
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    action TEXT NOT NULL,
    category TEXT NOT NULL,
    resource_id TEXT NOT NULL DEFAULT '',
    user TEXT NOT NULL DEFAULT 'system',
    changes TEXT NOT NULL DEFAULT '{}',
    old_values TEXT NOT NULL DEFAULT '{}',
    new_values TEXT NOT NULL DEFAULT '{}',
    ip_address TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    success INTEGER NOT NULL DEFAULT 1,
    error_message TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_category ON audit_log(category);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_resource ON audit_log(resource_id);

-- 11. Config Backup Metadata Table
-- 备份文件仍存放在 res/state/backups，结构化元数据存 system_runtime.db。
CREATE TABLE IF NOT EXISTS backup_metadata (
    backup_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    version TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    file_count INTEGER NOT NULL DEFAULT 0,
    total_size_bytes INTEGER NOT NULL DEFAULT 0,
    config_files TEXT NOT NULL DEFAULT '[]',
    includes_global_config INTEGER NOT NULL DEFAULT 0,
    includes_plugin_configs INTEGER NOT NULL DEFAULT 0,
    includes_accounts INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_backup_created ON backup_metadata(created_at DESC);

-- Initialize Schema Meta
INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
VALUES ('system_runtime', 1, '0.1.0', datetime('now'), 'Initial system runtime database schema with plugin whitelist and config audit tables');
