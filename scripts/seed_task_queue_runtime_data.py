#!/usr/bin/env python3
"""Seed task queue demo data into the real runtime.db for frontend testing.

This script targets the current repository runtime schema defined in
`res/schema/runtime_db_schema.sql`. It is intended for local manual testing of
the task queue page and related `/api/publish/*` endpoints while plugins and
the final task adapter are still being completed.

Default target database:
    res/vaults/platform_drafts/.hack3rxPublisher/runtime.db

Supported actions:
    seed   - Clear previous demo data and insert a fresh dataset
    clear  - Remove all demo rows inserted by this script
    show   - Print a short summary of current demo rows
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "res" / "vaults" / "platform_drafts" / ".hack3rxPublisher" / "runtime.db"

DEMO_REPO_ID = "tq_demo_repo"
DEMO_REPO_NAME = "Task Queue Demo Repo"
DEMO_PREFIX = "tq_demo"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso_at(*, minutes_ago: int = 0, minutes_from_now: int = 0) -> str:
    point = utcnow() - timedelta(minutes=minutes_ago) + timedelta(minutes=minutes_from_now)
    return point.isoformat()


def md5_text(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


@dataclass(frozen=True)
class DemoArticle:
    article_id: str
    title: str
    current_path: str
    directory_path: str


@dataclass(frozen=True)
class DemoTask:
    task_id: str
    article_id: str
    plugin_id: str
    platform_id: str
    account_id: str
    trigger_source: str
    task_type: str
    publish_mode: str
    status: str
    progress_percent: int
    current_step_code: str | None
    current_step_text: str | None
    priority_code: str
    queue_position: int | None
    retry_count: int
    max_retry_count: int
    challenge_type: str | None
    error_message: str | None
    started_at: str | None
    finished_at: str | None
    created_at: str
    updated_at: str


ARTICLES = [
    DemoArticle(
        article_id=f"{DEMO_PREFIX}_article_001",
        title="Obsidian 发布流程改造记录",
        current_path="docs/release-flow.md",
        directory_path="docs",
    ),
    DemoArticle(
        article_id=f"{DEMO_PREFIX}_article_002",
        title="多平台发布任务排队实验",
        current_path="notes/queue-lab.md",
        directory_path="notes",
    ),
    DemoArticle(
        article_id=f"{DEMO_PREFIX}_article_003",
        title="扫码挑战流程联调样例",
        current_path="notes/challenge-flow.md",
        directory_path="notes",
    ),
]


TASKS = [
    DemoTask(
        task_id=f"{DEMO_PREFIX}_task_running_001",
        article_id=ARTICLES[0].article_id,
        plugin_id="plugin-mp.weixin.qq.com",
        platform_id="mp.weixin.qq.com",
        account_id="wx_mp_main",
        trigger_source="manual",
        task_type="publish",
        publish_mode="auto",
        status="running",
        progress_percent=48,
        current_step_code="upload_cover",
        current_step_text="正在上传封面图",
        priority_code="high",
        queue_position=None,
        retry_count=0,
        max_retry_count=3,
        challenge_type=None,
        error_message=None,
        started_at=iso_at(minutes_ago=12),
        finished_at=None,
        created_at=iso_at(minutes_ago=14),
        updated_at=iso_at(minutes_ago=1),
    ),
    DemoTask(
        task_id=f"{DEMO_PREFIX}_task_pending_001",
        article_id=ARTICLES[1].article_id,
        plugin_id="plugin-mp.weixin.qq.com",
        platform_id="mp.weixin.qq.com",
        account_id="wx_mp_main",
        trigger_source="manual",
        task_type="publish",
        publish_mode="auto",
        status="pending",
        progress_percent=0,
        current_step_code="queued",
        current_step_text="等待队列调度",
        priority_code="normal",
        queue_position=1,
        retry_count=0,
        max_retry_count=3,
        challenge_type=None,
        error_message=None,
        started_at=None,
        finished_at=None,
        created_at=iso_at(minutes_ago=10),
        updated_at=iso_at(minutes_ago=10),
    ),
    DemoTask(
        task_id=f"{DEMO_PREFIX}_task_pending_002",
        article_id=ARTICLES[2].article_id,
        plugin_id="plugin-test-publish",
        platform_id="test.example.com",
        account_id="test_publish_primary",
        trigger_source="scheduled",
        task_type="publish",
        publish_mode="auto",
        status="pending",
        progress_percent=0,
        current_step_code="queued",
        current_step_text="等待执行窗口",
        priority_code="low",
        queue_position=2,
        retry_count=0,
        max_retry_count=1,
        challenge_type=None,
        error_message=None,
        started_at=None,
        finished_at=None,
        created_at=iso_at(minutes_ago=8),
        updated_at=iso_at(minutes_ago=8),
    ),
    DemoTask(
        task_id=f"{DEMO_PREFIX}_task_failed_001",
        article_id=ARTICLES[0].article_id,
        plugin_id="plugin-test-publish",
        platform_id="test.example.com",
        account_id="test_publish_primary",
        trigger_source="manual",
        task_type="publish",
        publish_mode="auto",
        status="failed",
        progress_percent=72,
        current_step_code="submit",
        current_step_text="提交平台接口时失败",
        priority_code="normal",
        queue_position=None,
        retry_count=1,
        max_retry_count=3,
        challenge_type=None,
        error_message="模拟网络抖动导致发布失败",
        started_at=iso_at(minutes_ago=30),
        finished_at=iso_at(minutes_ago=24),
        created_at=iso_at(minutes_ago=31),
        updated_at=iso_at(minutes_ago=24),
    ),
    DemoTask(
        task_id=f"{DEMO_PREFIX}_task_success_001",
        article_id=ARTICLES[1].article_id,
        plugin_id="plugin-mp.weixin.qq.com",
        platform_id="mp.weixin.qq.com",
        account_id="wx_mp_main",
        trigger_source="manual",
        task_type="publish",
        publish_mode="auto",
        status="success",
        progress_percent=100,
        current_step_code="finished",
        current_step_text="发布完成",
        priority_code="normal",
        queue_position=None,
        retry_count=0,
        max_retry_count=3,
        challenge_type=None,
        error_message=None,
        started_at=iso_at(minutes_ago=50),
        finished_at=iso_at(minutes_ago=46),
        created_at=iso_at(minutes_ago=52),
        updated_at=iso_at(minutes_ago=46),
    ),
    DemoTask(
        task_id=f"{DEMO_PREFIX}_task_challenge_001",
        article_id=ARTICLES[2].article_id,
        plugin_id="plugin-mp.weixin.qq.com",
        platform_id="mp.weixin.qq.com",
        account_id="wx_mp_main",
        trigger_source="manual",
        task_type="publish",
        publish_mode="one_click",
        status="waiting_challenge",
        progress_percent=64,
        current_step_code="challenge",
        current_step_text="等待扫码确认登录",
        priority_code="high",
        queue_position=None,
        retry_count=0,
        max_retry_count=2,
        challenge_type="qrcode",
        error_message=None,
        started_at=iso_at(minutes_ago=18),
        finished_at=None,
        created_at=iso_at(minutes_ago=20),
        updated_at=iso_at(minutes_ago=2),
    ),
]


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def ensure_runtime_tables(connection: sqlite3.Connection) -> None:
    required = {
        "repository_profile",
        "queue_runtime_state",
        "articles",
        "article_paths",
        "publish_tasks",
        "publish_task_targets",
        "publish_task_logs",
        "publish_task_challenges",
        "publish_records",
        "publish_record_addresses",
    }
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    existing = {row["name"] for row in rows}
    missing = sorted(required - existing)
    if missing:
        raise RuntimeError(
            "runtime.db is missing required tables for the task queue demo seed: "
            + ", ".join(missing)
        )


def clear_demo_data(connection: sqlite3.Connection) -> None:
    task_like = f"{DEMO_PREFIX}_task_%"
    article_like = f"{DEMO_PREFIX}_article_%"
    record_like = f"{DEMO_PREFIX}_record_%"

    connection.execute(
        "DELETE FROM publish_record_addresses WHERE record_id LIKE ?",
        (record_like,),
    )
    connection.execute(
        "DELETE FROM publish_records WHERE record_id LIKE ? OR repo_id = ?",
        (record_like, DEMO_REPO_ID),
    )
    connection.execute(
        "DELETE FROM publish_task_challenges WHERE task_id LIKE ?",
        (task_like,),
    )
    connection.execute(
        "DELETE FROM publish_task_logs WHERE task_id LIKE ?",
        (task_like,),
    )
    connection.execute(
        "DELETE FROM publish_task_targets WHERE task_id LIKE ?",
        (task_like,),
    )
    connection.execute(
        "DELETE FROM publish_tasks WHERE task_id LIKE ?",
        (task_like,),
    )
    connection.execute(
        "DELETE FROM article_paths WHERE article_id LIKE ?",
        (article_like,),
    )
    connection.execute(
        "DELETE FROM articles WHERE article_id LIKE ? OR repo_id = ?",
        (article_like, DEMO_REPO_ID),
    )
    connection.execute(
        "DELETE FROM queue_runtime_state WHERE repo_id = ?",
        (DEMO_REPO_ID,),
    )
    connection.execute(
        "DELETE FROM repository_profile WHERE repo_id = ?",
        (DEMO_REPO_ID,),
    )


def seed_repository_profile(connection: sqlite3.Connection) -> None:
    now = iso_at()
    repo_root = str(PROJECT_ROOT.resolve())
    connection.execute(
        """
        INSERT OR REPLACE INTO repository_profile (
            repo_id, repo_name, repo_root, attachment_root, repo_fingerprint,
            default_branch, default_locale, default_timezone, status,
            last_scan_at, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            DEMO_REPO_ID,
            DEMO_REPO_NAME,
            repo_root,
            repo_root,
            md5_text(f"{DEMO_REPO_ID}:{repo_root}"),
            "main",
            "zh-CN",
            "Asia/Shanghai",
            "active",
            now,
            now,
            now,
        ),
    )


def seed_queue_runtime_state(connection: sqlite3.Connection, *, paused: bool) -> None:
    connection.execute(
        """
        INSERT OR REPLACE INTO queue_runtime_state (
            repo_id, is_paused, pause_reason, updated_at
        ) VALUES (?, ?, ?, ?)
        """,
        (
            DEMO_REPO_ID,
            1 if paused else 0,
            "demo_pause_state" if paused else None,
            iso_at(),
        ),
    )


def seed_articles(connection: sqlite3.Connection) -> None:
    for article in ARTICLES:
        now = iso_at(minutes_ago=60)
        connection.execute(
            """
            INSERT OR REPLACE INTO articles (
                article_id, repo_id, current_path, directory_path, title, summary,
                content_md5, metadata_md5, status, word_count, size_bytes,
                source_type, visibility_type, is_content_latest, last_modified_at,
                created_at, updated_at, deleted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                article.article_id,
                DEMO_REPO_ID,
                article.current_path,
                article.directory_path,
                article.title,
                f"{article.title} 的演示摘要",
                md5_text(article.title),
                md5_text(f"meta:{article.article_id}"),
                "active",
                1200,
                4096,
                "markdown",
                "public",
                1,
                iso_at(minutes_ago=45),
                now,
                now,
                None,
            ),
        )
        connection.execute(
            """
            INSERT INTO article_paths (
                article_id, path, is_current, is_deleted, recorded_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                article.article_id,
                article.current_path,
                1,
                0,
                iso_at(minutes_ago=45),
            ),
        )


def seed_tasks(connection: sqlite3.Connection) -> None:
    for task in TASKS:
        payload = {
            "plugin_id": task.plugin_id,
            "account_id": task.account_id,
            "article_id": task.article_id,
            "task_id": task.task_id,
        }
        connection.execute(
            """
            INSERT INTO publish_tasks (
                task_id, repo_id, article_id, trigger_source, task_type,
                publish_mode, status, progress_percent, current_step_code,
                current_step_text, priority_code, queue_position, retry_count,
                max_retry_count, challenge_type, request_payload_json,
                error_message, started_at, finished_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task.task_id,
                DEMO_REPO_ID,
                task.article_id,
                task.trigger_source,
                task.task_type,
                task.publish_mode,
                task.status,
                task.progress_percent,
                task.current_step_code,
                task.current_step_text,
                task.priority_code,
                task.queue_position,
                task.retry_count,
                task.max_retry_count,
                task.challenge_type,
                dumps(payload),
                task.error_message,
                task.started_at,
                task.finished_at,
                task.created_at,
                task.updated_at,
            ),
        )

        connection.execute(
            """
            INSERT INTO publish_task_targets (
                target_id, task_id, plugin_id, platform_id, account_id,
                target_type, status, step_code, remote_draft_id, remote_article_id,
                error_message, started_at, finished_at, result_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"{task.task_id}_target_001",
                task.task_id,
                task.plugin_id,
                task.platform_id,
                task.account_id,
                "publish",
                task.status,
                task.current_step_code,
                f"draft_{task.task_id[-3:]}",
                f"remote_{task.task_id[-3:]}" if task.status == "success" else None,
                task.error_message,
                task.started_at,
                task.finished_at,
                dumps({"progress": task.progress_percent, "status": task.status}),
                task.created_at,
                task.updated_at,
            ),
        )


def seed_logs(connection: sqlite3.Connection) -> None:
    logs = [
        ("running_001", f"{DEMO_PREFIX}_task_running_001", "info", "task_created", "任务已创建", 14),
        ("running_002", f"{DEMO_PREFIX}_task_running_001", "info", "content_prepared", "内容转换完成，准备上传封面", 8),
        ("running_003", f"{DEMO_PREFIX}_task_running_001", "info", "cover_uploading", "正在上传封面图", 1),
        ("pending_001", f"{DEMO_PREFIX}_task_pending_001", "info", "queued", "任务进入等待队列", 10),
        ("pending_002", f"{DEMO_PREFIX}_task_pending_002", "info", "scheduled", "任务由定时计划触发，等待执行", 8),
        ("failed_001", f"{DEMO_PREFIX}_task_failed_001", "info", "publish_started", "开始调用平台发布接口", 30),
        ("failed_002", f"{DEMO_PREFIX}_task_failed_001", "error", "publish_failed", "平台接口返回超时错误", 24),
        ("success_001", f"{DEMO_PREFIX}_task_success_001", "info", "publish_started", "开始发布任务", 50),
        ("success_002", f"{DEMO_PREFIX}_task_success_001", "info", "publish_finished", "平台返回发布成功", 46),
        ("challenge_001", f"{DEMO_PREFIX}_task_challenge_001", "info", "publish_started", "开始一键发布", 18),
        ("challenge_002", f"{DEMO_PREFIX}_task_challenge_001", "warning", "challenge_required", "平台要求扫码确认", 2),
    ]
    for suffix, task_id, level, event_code, message, minutes_ago in logs:
        connection.execute(
            """
            INSERT INTO publish_task_logs (
                log_id, task_id, target_id, level, event_code, message, detail_json, occurred_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"{DEMO_PREFIX}_log_{suffix}",
                task_id,
                f"{task_id}_target_001",
                level,
                event_code,
                message,
                dumps({"source": "seed_script"}),
                iso_at(minutes_ago=minutes_ago),
            ),
        )


def seed_challenges(connection: sqlite3.Connection) -> None:
    task_id = f"{DEMO_PREFIX}_task_challenge_001"
    connection.execute(
        """
        INSERT INTO publish_task_challenges (
            challenge_id, task_id, target_id, challenge_type, status,
            qr_code_url, expires_at, payload_json, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            f"{DEMO_PREFIX}_challenge_001",
            task_id,
            f"{task_id}_target_001",
            "qrcode",
            "pending",
            "https://example.com/demo-qr-code.png",
            iso_at(minutes_from_now=8),
            dumps(
                {
                    "title": "请使用手机扫码确认",
                    "ticket": "demo-ticket-001",
                    "hint": "该数据用于任务队列页调试",
                }
            ),
            iso_at(minutes_ago=2),
            iso_at(minutes_ago=2),
        ),
    )


def seed_records(connection: sqlite3.Connection) -> None:
    success_task = next(task for task in TASKS if task.status == "success")
    failed_task = next(task for task in TASKS if task.status == "failed")

    records = [
        (
            f"{DEMO_PREFIX}_record_success_001",
            success_task,
            "success",
            "draft_001",
            "wx_article_001",
            "https://mp.weixin.qq.com/s/demo-article-001",
        ),
        (
            f"{DEMO_PREFIX}_record_failed_001",
            failed_task,
            "failed",
            "draft_002",
            None,
            None,
        ),
    ]

    for record_id, task, status, draft_id, platform_article_id, address in records:
        connection.execute(
            """
            INSERT INTO publish_records (
                record_id, repo_id, article_id, plugin_id, platform_id, account_id,
                task_id, publish_profile_id, version_no, status, draft_id,
                platform_article_id, title_snapshot, content_md5, published_at,
                last_synced_at, result_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                DEMO_REPO_ID,
                task.article_id,
                task.plugin_id,
                task.platform_id,
                task.account_id,
                task.task_id,
                None,
                1,
                status,
                draft_id,
                platform_article_id,
                next(article.title for article in ARTICLES if article.article_id == task.article_id),
                md5_text(task.task_id),
                task.finished_at,
                task.updated_at,
                dumps({"source": "seed_script", "status": status}),
                task.created_at,
                task.updated_at,
            ),
        )

        if address:
            connection.execute(
                """
                INSERT INTO publish_record_addresses (
                    record_id, address_type, address_value, is_primary, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    "public_url",
                    address,
                    1,
                    task.updated_at,
                ),
            )


def seed_demo_data(connection: sqlite3.Connection, *, paused: bool) -> None:
    clear_demo_data(connection)
    seed_repository_profile(connection)
    seed_queue_runtime_state(connection, paused=paused)
    seed_articles(connection)
    seed_tasks(connection)
    seed_logs(connection)
    seed_challenges(connection)
    seed_records(connection)


def show_demo_summary(connection: sqlite3.Connection) -> None:
    rows = connection.execute(
        """
        SELECT task_id, status, progress_percent, current_step_text, queue_position, updated_at
        FROM publish_tasks
        WHERE task_id LIKE ?
        ORDER BY created_at
        """,
        (f"{DEMO_PREFIX}_task_%",),
    ).fetchall()

    print(f"数据库: {connection.execute('PRAGMA database_list').fetchone()[2]}")
    print(f"演示任务数: {len(rows)}")
    for row in rows:
        print(
            f"- {row['task_id']} | {row['status']} | progress={row['progress_percent']} | "
            f"queue={row['queue_position']} | step={row['current_step_text'] or '-'}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed task queue demo data into the runtime database."
    )
    parser.add_argument(
        "action",
        choices=("seed", "clear", "show"),
        nargs="?",
        default="seed",
        help="Action to perform. Default: seed",
    )
    parser.add_argument(
        "--db-path",
        default=str(DEFAULT_DB_PATH),
        help=f"Path to runtime.db. Default: {DEFAULT_DB_PATH}",
    )
    parser.add_argument(
        "--paused",
        action="store_true",
        help="Seed queue_runtime_state as paused.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    db_path = Path(args.db_path).resolve()

    with connect(db_path) as connection:
        ensure_runtime_tables(connection)

        if args.action == "clear":
            clear_demo_data(connection)
            connection.commit()
            print(f"已清理任务队列演示数据: {db_path}")
            return 0

        if args.action == "seed":
            seed_demo_data(connection, paused=args.paused)
            connection.commit()
            print(f"已写入任务队列演示数据: {db_path}")
            show_demo_summary(connection)
            print("")
            print("说明:")
            print("- 该脚本写入的是当前真实 runtime.db schema。")
            print("- 当前 /api/publish/tasks 若仍未对齐新版表结构，页面可能还不能完整渲染这些数据。")
            return 0

        show_demo_summary(connection)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
