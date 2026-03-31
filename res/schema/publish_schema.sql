-- Publishing module database schema for repository-level runtime.db
-- This file defines tables for publish tasks, targets, logs, challenges, records, and messages

-- Publish tasks main table
CREATE TABLE IF NOT EXISTS publish_tasks (
    task_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    article_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    publish_mode TEXT NOT NULL DEFAULT 'auto',
    challenge_type TEXT,
    error_message TEXT,
    plugin_task_id TEXT,
    request_payload_json TEXT NOT NULL DEFAULT '{}',
    account_context_json TEXT NOT NULL DEFAULT '{}',
    login_payload_json TEXT NOT NULL DEFAULT '{}',
    validated_payload_json TEXT NOT NULL DEFAULT '{}',
    transformed_content_json TEXT NOT NULL DEFAULT '{}',
    result_json TEXT NOT NULL DEFAULT '{}',
    raw_response_json TEXT NOT NULL DEFAULT '{}',
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Index for publish_tasks lookups
CREATE INDEX IF NOT EXISTS idx_publish_tasks_article_id ON publish_tasks(article_id);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_status ON publish_tasks(status);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_plugin_id ON publish_tasks(plugin_id);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_account_id ON publish_tasks(account_id);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_updated_at ON publish_tasks(updated_at DESC);

-- Publish task targets (for multi-target publishing)
CREATE TABLE IF NOT EXISTS publish_task_targets (
    target_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    target_type TEXT NOT NULL DEFAULT 'platform',
    platform_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    priority INTEGER NOT NULL DEFAULT 0,
    config_json TEXT NOT NULL DEFAULT '{}',
    result_json TEXT NOT NULL DEFAULT '{}',
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_task_targets_task_id ON publish_task_targets(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_task_targets_status ON publish_task_targets(status);

-- Publish task logs (history entries)
CREATE TABLE IF NOT EXISTS publish_task_logs (
    log_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    status TEXT NOT NULL,
    event TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_task_logs_task_id ON publish_task_logs(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_task_logs_created_at ON publish_task_logs(created_at DESC);

-- Publish task challenges
CREATE TABLE IF NOT EXISTS publish_task_challenges (
    challenge_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    challenge_type TEXT NOT NULL,
    challenge_payload_json TEXT NOT NULL DEFAULT '{}',
    resolved_at TEXT,
    resolution_payload_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_task_challenges_task_id ON publish_task_challenges(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_task_challenges_type ON publish_task_challenges(challenge_type);

-- Publish records (execution results)
CREATE TABLE IF NOT EXISTS publish_records (
    record_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    plugin_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    article_id TEXT NOT NULL,
    status TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'publish',
    publish_method TEXT,
    draft_id TEXT,
    platform_article_id TEXT,
    challenge_type TEXT,
    error_message TEXT,
    result_json TEXT NOT NULL DEFAULT '{}',
    raw_response_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_records_task_id ON publish_records(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_records_article_id ON publish_records(article_id);
CREATE INDEX IF NOT EXISTS idx_publish_records_status ON publish_records(status);
CREATE INDEX IF NOT EXISTS idx_publish_records_created_at ON publish_records(created_at DESC);

-- Publish record addresses (platform-specific URLs/IDs)
CREATE TABLE IF NOT EXISTS publish_record_addresses (
    address_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    address_type TEXT NOT NULL,
    address_value TEXT NOT NULL,
    platform TEXT,
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (record_id) REFERENCES publish_records(record_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_record_addresses_record_id ON publish_record_addresses(record_id);
CREATE INDEX IF NOT EXISTS idx_publish_record_addresses_type ON publish_record_addresses(address_type);

-- Plugin messages (fact table for messages from plugins)
CREATE TABLE IF NOT EXISTS plugin_messages (
    message_id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    account_id TEXT NOT NULL DEFAULT '',
    task_id TEXT NOT NULL DEFAULT '',
    level TEXT NOT NULL DEFAULT 'info',
    category TEXT NOT NULL DEFAULT 'log',
    code TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    display_json TEXT NOT NULL DEFAULT '{}',
    action_json TEXT,
    raw_json TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_plugin_messages_plugin_id ON plugin_messages(plugin_id);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_account_id ON plugin_messages(account_id);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_task_id ON plugin_messages(task_id);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_status ON plugin_messages(status);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_level ON plugin_messages(level);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_category ON plugin_messages(category);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_created_at ON plugin_messages(created_at DESC);

-- Message polling cursors (for plugin message queue polling)
CREATE TABLE IF NOT EXISTS plugin_message_cursors (
    cursor_key TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL,
    account_id TEXT NOT NULL DEFAULT '',
    task_id TEXT NOT NULL DEFAULT '',
    levels_filter TEXT NOT NULL DEFAULT '',
    cursor_value TEXT,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_plugin_message_cursors_plugin_id ON plugin_message_cursors(plugin_id);
