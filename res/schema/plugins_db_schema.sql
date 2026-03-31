-- Plugins Database Schema
-- 用于存储插件相关的持久数据：安装白名单、插件元数据缓存等
-- 位置: {项目根}/res/db/plugins.db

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

-- 2. Plugin Whitelist Table
-- 存储允许安装的插件 zip 包的 md5 值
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

-- 3. Plugin Install Logs Table
-- 记录插件安装历史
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

-- Initialize Schema Meta
INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
VALUES ('plugins', 1, '0.1.0', datetime('now'), 'Initial plugins database schema with whitelist');
