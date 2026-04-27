-- Runtime Database Schema
-- 用于存储仓库级运行数据，包括文章、任务、消息、分析等
-- 位置: {仓库根}/.hack3rxPublisher/runtime.db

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

-- 2. Repository Profile Table
CREATE TABLE IF NOT EXISTS repository_profile (
    repo_id TEXT PRIMARY KEY,
    repo_name TEXT NOT NULL,
    repo_root TEXT NOT NULL,
    attachment_root TEXT,
    repo_fingerprint TEXT NOT NULL UNIQUE,
    default_branch TEXT,
    default_locale TEXT,
    default_timezone TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    last_scan_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 3. Directory Rules Table
CREATE TABLE IF NOT EXISTS directory_rules (
    rule_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    directory_path TEXT NOT NULL,
    display_name TEXT,
    category_codes_json TEXT,
    cover_asset_path TEXT,
    publish_prefix TEXT,
    publish_suffix TEXT,
    publish_profile_id TEXT,
    apply_to_subdirectories INTEGER NOT NULL DEFAULT 0,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    CHECK(json_valid(category_codes_json) OR category_codes_json IS NULL)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_directory_rules_repo_path ON directory_rules(repo_id, directory_path);
CREATE INDEX IF NOT EXISTS idx_directory_rules_enabled ON directory_rules(repo_id, is_enabled);

-- 4. Articles Table
CREATE TABLE IF NOT EXISTS articles (
    article_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    current_path TEXT NOT NULL,
    directory_path TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT,
    content_md5 TEXT NOT NULL,
    metadata_md5 TEXT,
    status TEXT NOT NULL,
    word_count INTEGER,
    size_bytes INTEGER,
    source_type TEXT NOT NULL DEFAULT 'markdown',
    visibility_type TEXT NOT NULL DEFAULT 'public',
    is_content_latest INTEGER NOT NULL DEFAULT 1,
    marker_name TEXT,
    marker_version INTEGER,
    metadata_content_md5 TEXT,
    published_platforms_json TEXT,
    has_metadata_block INTEGER NOT NULL DEFAULT 0,
    content_updated INTEGER NOT NULL DEFAULT 0,
    last_modified_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    deleted_at TEXT,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_articles_repo_path ON articles(repo_id, current_path);
CREATE INDEX IF NOT EXISTS idx_articles_status ON articles(repo_id, status, updated_at);
CREATE INDEX IF NOT EXISTS idx_articles_directory ON articles(directory_path);
CREATE INDEX IF NOT EXISTS idx_articles_content_md5 ON articles(content_md5);

-- 5. Article Paths Table
CREATE TABLE IF NOT EXISTS article_paths (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id TEXT NOT NULL,
    path TEXT NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 0,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    recorded_at TEXT NOT NULL,
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_article_paths_article ON article_paths(article_id);
CREATE INDEX IF NOT EXISTS idx_article_paths_current ON article_paths(article_id, is_current);
CREATE UNIQUE INDEX IF NOT EXISTS idx_article_paths_unique ON article_paths(article_id, path);

-- 6. Article Tags Table
CREATE TABLE IF NOT EXISTS article_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id TEXT NOT NULL,
    tag_name TEXT NOT NULL,
    tag_source TEXT NOT NULL DEFAULT 'metadata',
    created_at TEXT NOT NULL,
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_article_tags_unique ON article_tags(article_id, tag_name);
CREATE INDEX IF NOT EXISTS idx_article_tags_name ON article_tags(tag_name);

-- 7. File Metadata Table
-- Non-Markdown file metadata belongs to the same repository runtime database.
CREATE TABLE IF NOT EXISTS file_metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT NOT NULL UNIQUE,
    file_md5 TEXT NOT NULL,
    article_id TEXT,
    tags_json TEXT,
    resource_type TEXT DEFAULT 'local',
    paid_price REAL,
    published_platforms_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_file_path ON file_metadata(file_path);
CREATE INDEX IF NOT EXISTS idx_file_md5 ON file_metadata(file_md5);
CREATE INDEX IF NOT EXISTS idx_file_article_id ON file_metadata(article_id);

-- 8. Publish Profiles Table
CREATE TABLE IF NOT EXISTS publish_profiles (
    profile_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    name TEXT NOT NULL,
    plugin_id TEXT NOT NULL,
    is_default INTEGER NOT NULL DEFAULT 0,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    CHECK(json_valid(payload_json))
);

CREATE INDEX IF NOT EXISTS idx_publish_profiles_repo ON publish_profiles(repo_id);
CREATE INDEX IF NOT EXISTS idx_publish_profiles_plugin ON publish_profiles(plugin_id);

-- 8. Queue Runtime State Table
CREATE TABLE IF NOT EXISTS queue_runtime_state (
    repo_id TEXT PRIMARY KEY,
    is_paused INTEGER NOT NULL DEFAULT 0,
    pause_reason TEXT,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
);

-- 9. Publish Tasks Table
CREATE TABLE IF NOT EXISTS publish_tasks (
    task_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    article_id TEXT,
    trigger_source TEXT NOT NULL,
    task_type TEXT NOT NULL,
    publish_mode TEXT NOT NULL,
    status TEXT NOT NULL,
    progress_percent INTEGER NOT NULL DEFAULT 0,
    current_step_code TEXT,
    current_step_text TEXT,
    priority_code TEXT NOT NULL DEFAULT 'normal',
    queue_position INTEGER,
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retry_count INTEGER NOT NULL DEFAULT 0,
    challenge_type TEXT,
    request_payload_json TEXT,
    error_message TEXT,
    started_at TEXT,
    finished_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE SET NULL,
    CHECK(json_valid(request_payload_json) OR request_payload_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_publish_tasks_repo ON publish_tasks(repo_id);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_status ON publish_tasks(repo_id, status);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_article ON publish_tasks(article_id);
CREATE INDEX IF NOT EXISTS idx_publish_tasks_created_at ON publish_tasks(created_at);

-- 10. Publish Task Targets Table
CREATE TABLE IF NOT EXISTS publish_task_targets (
    target_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    plugin_id TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    account_id TEXT,
    target_type TEXT NOT NULL DEFAULT 'publish',
    status TEXT NOT NULL,
    step_code TEXT,
    remote_draft_id TEXT,
    remote_article_id TEXT,
    error_message TEXT,
    started_at TEXT,
    finished_at TEXT,
    result_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE,
    CHECK(json_valid(result_json) OR result_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_publish_task_targets_task ON publish_task_targets(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_task_targets_status ON publish_task_targets(status);
CREATE INDEX IF NOT EXISTS idx_publish_task_targets_plugin ON publish_task_targets(plugin_id);

-- 11. Publish Task Logs Table
CREATE TABLE IF NOT EXISTS publish_task_logs (
    log_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    target_id TEXT,
    level TEXT NOT NULL,
    event_code TEXT NOT NULL,
    message TEXT NOT NULL,
    detail_json TEXT,
    occurred_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE,
    FOREIGN KEY (target_id) REFERENCES publish_task_targets(target_id) ON DELETE SET NULL,
    CHECK(json_valid(detail_json) OR detail_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_publish_task_logs_task ON publish_task_logs(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_task_logs_occurred_at ON publish_task_logs(occurred_at);

-- 12. Publish Task Challenges Table
CREATE TABLE IF NOT EXISTS publish_task_challenges (
    challenge_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    target_id TEXT,
    challenge_type TEXT NOT NULL,
    status TEXT NOT NULL,
    qr_code_url TEXT,
    expires_at TEXT,
    payload_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE CASCADE,
    FOREIGN KEY (target_id) REFERENCES publish_task_targets(target_id) ON DELETE SET NULL,
    CHECK(json_valid(payload_json) OR payload_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_publish_task_challenges_task ON publish_task_challenges(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_task_challenges_status ON publish_task_challenges(status);

-- 13. Publish Records Table
CREATE TABLE IF NOT EXISTS publish_records (
    record_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    article_id TEXT NOT NULL,
    plugin_id TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    account_id TEXT,
    task_id TEXT,
    publish_profile_id TEXT,
    version_no INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL,
    draft_id TEXT,
    platform_article_id TEXT,
    title_snapshot TEXT NOT NULL,
    content_md5 TEXT NOT NULL,
    published_at TEXT,
    last_synced_at TEXT,
    result_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE SET NULL,
    FOREIGN KEY (publish_profile_id) REFERENCES publish_profiles(profile_id) ON DELETE SET NULL,
    CHECK(json_valid(result_json) OR result_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_publish_records_article ON publish_records(article_id, platform_id, published_at);
CREATE INDEX IF NOT EXISTS idx_publish_records_task ON publish_records(task_id);
CREATE INDEX IF NOT EXISTS idx_publish_records_status ON publish_records(status);
CREATE INDEX IF NOT EXISTS idx_publish_records_content_md5 ON publish_records(content_md5);

-- 14. Publish Record Addresses Table
CREATE TABLE IF NOT EXISTS publish_record_addresses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id TEXT NOT NULL,
    address_type TEXT NOT NULL,
    address_value TEXT NOT NULL,
    is_primary INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (record_id) REFERENCES publish_records(record_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_record_addresses_record ON publish_record_addresses(record_id);
CREATE INDEX IF NOT EXISTS idx_publish_record_addresses_type ON publish_record_addresses(record_id, address_type);

-- 15. Asset Publish Mappings Table
CREATE TABLE IF NOT EXISTS asset_publish_mappings (
    mapping_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    local_asset_path TEXT NOT NULL,
    asset_md5 TEXT NOT NULL,
    plugin_id TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    account_id TEXT,
    remote_asset_id TEXT,
    remote_url TEXT,
    last_used_article_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_asset_mappings_unique ON asset_publish_mappings(asset_md5, plugin_id, platform_id, account_id);
CREATE INDEX IF NOT EXISTS idx_asset_mappings_md5 ON asset_publish_mappings(asset_md5);
CREATE INDEX IF NOT EXISTS idx_asset_mappings_remote ON asset_publish_mappings(remote_asset_id);

-- 16. Plugin Messages Table
CREATE TABLE IF NOT EXISTS plugin_messages (
    message_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_module TEXT NOT NULL,
    plugin_id TEXT,
    account_id TEXT,
    task_id TEXT,
    article_id TEXT,
    category TEXT NOT NULL,
    level TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    platform_tags_json TEXT,
    detail_payload_json TEXT,
    action_payload_json TEXT,
    requires_user_action INTEGER NOT NULL DEFAULT 0,
    sticky INTEGER NOT NULL DEFAULT 0,
    unread INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'pending',
    occurred_at TEXT NOT NULL,
    read_at TEXT,
    dismissed_at TEXT,
    expires_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES publish_tasks(task_id) ON DELETE SET NULL,
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE SET NULL,
    CHECK(json_valid(platform_tags_json) OR platform_tags_json IS NULL),
    CHECK(json_valid(detail_payload_json) OR detail_payload_json IS NULL),
    CHECK(json_valid(action_payload_json) OR action_payload_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_plugin_messages_repo_unread ON plugin_messages(repo_id, unread, occurred_at);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_task_category ON plugin_messages(task_id, category);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_status ON plugin_messages(status);
CREATE INDEX IF NOT EXISTS idx_plugin_messages_occurred_at ON plugin_messages(occurred_at);

-- 17. Analytics Job Runs Table
CREATE TABLE IF NOT EXISTS analytics_job_runs (
    job_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    job_name TEXT NOT NULL,
    job_scope TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    detail_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    CHECK(json_valid(detail_json) OR detail_json IS NULL)
);

CREATE INDEX IF NOT EXISTS idx_analytics_job_runs_repo ON analytics_job_runs(repo_id);
CREATE INDEX IF NOT EXISTS idx_analytics_job_runs_started_at ON analytics_job_runs(started_at);

-- 18. Analytics Platform Daily Table
CREATE TABLE IF NOT EXISTS analytics_platform_daily (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repo_id TEXT NOT NULL,
    stat_date TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    publish_count INTEGER NOT NULL DEFAULT 0,
    read_count INTEGER NOT NULL DEFAULT 0,
    like_count INTEGER NOT NULL DEFAULT 0,
    comment_count INTEGER NOT NULL DEFAULT 0,
    favorite_count INTEGER NOT NULL DEFAULT 0,
    share_count INTEGER NOT NULL DEFAULT 0,
    follow_count INTEGER NOT NULL DEFAULT 0,
    fans_delta INTEGER NOT NULL DEFAULT 0,
    revenue_amount REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_analytics_platform_daily_unique ON analytics_platform_daily(repo_id, stat_date, platform_id);
CREATE INDEX IF NOT EXISTS idx_analytics_platform_daily_date ON analytics_platform_daily(stat_date);
CREATE INDEX IF NOT EXISTS idx_analytics_platform_daily_platform ON analytics_platform_daily(platform_id);

-- 19. Analytics Article Snapshots Table
CREATE TABLE IF NOT EXISTS analytics_article_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    article_id TEXT NOT NULL,
    article_title_snapshot TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    record_id TEXT,
    snapshot_date TEXT NOT NULL,
    read_count INTEGER NOT NULL DEFAULT 0,
    like_count INTEGER NOT NULL DEFAULT 0,
    comment_count INTEGER NOT NULL DEFAULT 0,
    share_count INTEGER NOT NULL DEFAULT 0,
    favorite_count INTEGER NOT NULL DEFAULT 0,
    revenue_amount REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE,
    FOREIGN KEY (record_id) REFERENCES publish_records(record_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_analytics_article_snapshots_article ON analytics_article_snapshots(article_id, snapshot_date);
CREATE INDEX IF NOT EXISTS idx_analytics_article_snapshots_platform ON analytics_article_snapshots(platform_id, snapshot_date);
CREATE INDEX IF NOT EXISTS idx_analytics_article_snapshots_date ON analytics_article_snapshots(snapshot_date);

-- 20. Analytics Tag Daily Table
CREATE TABLE IF NOT EXISTS analytics_tag_daily (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repo_id TEXT NOT NULL,
    stat_date TEXT NOT NULL,
    platform_id TEXT NOT NULL,
    tag_name TEXT NOT NULL,
    article_count INTEGER NOT NULL DEFAULT 0,
    read_count INTEGER NOT NULL DEFAULT 0,
    engagement_count INTEGER NOT NULL DEFAULT 0,
    revenue_amount REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (repo_id) REFERENCES repository_profile(repo_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_analytics_tag_daily_unique ON analytics_tag_daily(repo_id, stat_date, platform_id, tag_name);
CREATE INDEX IF NOT EXISTS idx_analytics_tag_daily_date ON analytics_tag_daily(stat_date);
CREATE INDEX IF NOT EXISTS idx_analytics_tag_daily_tag ON analytics_tag_daily(tag_name);

-- Initialize Schema Meta
INSERT OR IGNORE INTO schema_meta (schema_name, schema_version, app_version, applied_at, notes)
VALUES ('runtime', 1, '0.1.0', datetime('now'), 'Initial runtime database schema');
