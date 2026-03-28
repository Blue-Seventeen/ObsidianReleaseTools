from __future__ import annotations

import importlib.util
import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

from common.constants import (
    MARKTRANS_DATABASE_FILE,
    MARKTRANS_DB_FILE,
    MARKTRANS_PARSER_FILE,
    MARKTRANS_TRANSLATOR_FILE,
)


def _load_module_from_file(module_name: str, file_path: Path):
    if not file_path.exists():
        raise FileNotFoundError(f"MarkTrans module not found: {file_path}")

    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from path: {file_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=1)
def get_marktrans_database_module():
    return _load_module_from_file("plugin_mp_marktrans_database", MARKTRANS_DATABASE_FILE)


@lru_cache(maxsize=1)
def get_marktrans_parser_class():
    module = _load_module_from_file("plugin_mp_marktrans_parser", MARKTRANS_PARSER_FILE)
    parser_class = getattr(module, "MarkdownASTParser", None)
    if parser_class is None:
        raise RuntimeError("MarkdownASTParser was not found in vendored MarkTrans")
    return parser_class


@lru_cache(maxsize=1)
def get_marktrans_translator_class():
    module = _load_module_from_file("plugin_mp_marktrans_translator", MARKTRANS_TRANSLATOR_FILE)
    translator_class = getattr(module, "ASTHtmlTranslator", None)
    if translator_class is None:
        raise RuntimeError("ASTHtmlTranslator was not found in vendored MarkTrans")
    return translator_class


def ensure_marktrans_assets(db_path: Path = MARKTRANS_DB_FILE) -> Path:
    module = get_marktrans_database_module()
    init_db = getattr(module, "init_db", None)
    if callable(init_db):
        init_db()

    resolved_db_path = Path(db_path)
    if not resolved_db_path.exists():
        raise FileNotFoundError(f"MarkTrans database not found: {resolved_db_path}")
    return resolved_db_path


def get_marktrans_db_connection(db_path: Path = MARKTRANS_DB_FILE) -> sqlite3.Connection:
    resolved_db_path = ensure_marktrans_assets(db_path)
    connection = sqlite3.connect(resolved_db_path)
    connection.row_factory = sqlite3.Row
    return connection


def normalize_marktrans_ast(article_ast: Any | None) -> list[dict[str, Any]] | None:
    if article_ast is None:
        return None

    candidate = article_ast
    if isinstance(candidate, str):
        raw = candidate.strip()
        if not raw:
            return None
        candidate = json.loads(raw)

    if isinstance(candidate, list):
        return candidate

    if isinstance(candidate, dict):
        children = candidate.get("children")
        if str(candidate.get("type") or "").lower() == "root" and isinstance(children, list):
            return children

    raise ValueError("article_ast must be a MarkTrans token list or a root node with children")


def list_marktrans_styles(db_path: Path = MARKTRANS_DB_FILE) -> list[dict[str, Any]]:
    connection = get_marktrans_db_connection(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, style_name, is_active, is_deletable, remark FROM mapping_style ORDER BY id ASC"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


def get_active_marktrans_style(db_path: Path = MARKTRANS_DB_FILE) -> dict[str, Any] | None:
    connection = get_marktrans_db_connection(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, style_name, is_active, is_deletable, remark FROM mapping_style WHERE is_active = 1 ORDER BY id ASC LIMIT 1"
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def activate_marktrans_style(style_id: int, db_path: Path = MARKTRANS_DB_FILE) -> dict[str, Any]:
    normalized_style_id = int(style_id)
    connection = get_marktrans_db_connection(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute("UPDATE mapping_style SET is_active = 0")
        cursor.execute("UPDATE mapping_style SET is_active = 1 WHERE id = ?", (normalized_style_id,))
        connection.commit()
        if cursor.rowcount == 0:
            raise ValueError(f"MarkTrans style id does not exist: {normalized_style_id}")
    finally:
        connection.close()

    active_style = get_active_marktrans_style(db_path)
    if active_style is None:
        raise ValueError("Unable to determine the active MarkTrans style after activation")
    return active_style


def parse_markdown_to_ast(
    markdown_text: str,
    *,
    attachment_directory_path: str = "",
    db_path: Path = MARKTRANS_DB_FILE,
) -> list[dict[str, Any]]:
    parser_class = get_marktrans_parser_class()
    resolved_db_path = ensure_marktrans_assets(db_path)
    parser = parser_class(
        db_path=str(resolved_db_path),
        attachment_directory_path=attachment_directory_path or None,
    )
    return parser.parse(markdown_text)


def parse_markdown_file_to_ast(
    markdown_file_path: str,
    *,
    attachment_directory_path: str = "",
    db_path: Path = MARKTRANS_DB_FILE,
) -> list[dict[str, Any]]:
    file_path = Path(markdown_file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Markdown file does not exist: {markdown_file_path}")

    markdown_text = file_path.read_text(encoding="utf-8")
    resolved_attachment_dir = attachment_directory_path or str(file_path.resolve().parent)
    return parse_markdown_to_ast(
        markdown_text,
        attachment_directory_path=resolved_attachment_dir,
        db_path=db_path,
    )


def translate_marktrans_ast(
    article_ast: Any,
    *,
    style_id: int = 0,
    db_path: Path = MARKTRANS_DB_FILE,
) -> str:
    normalized_ast = normalize_marktrans_ast(article_ast)
    if normalized_ast is None:
        return ""

    resolved_db_path = ensure_marktrans_assets(db_path)
    if style_id:
        activate_marktrans_style(style_id, db_path=resolved_db_path)

    translator_class = get_marktrans_translator_class()
    translator = translator_class(str(resolved_db_path))
    return translator.translate(normalized_ast)


def transform_markdown_to_html(
    markdown_text: str,
    *,
    attachment_directory_path: str = "",
    style_id: int = 0,
    db_path: Path = MARKTRANS_DB_FILE,
) -> tuple[str, list[dict[str, Any]]]:
    ast_tokens = parse_markdown_to_ast(
        markdown_text,
        attachment_directory_path=attachment_directory_path,
        db_path=db_path,
    )
    html_output = translate_marktrans_ast(
        ast_tokens,
        style_id=style_id,
        db_path=db_path,
    )
    return html_output, ast_tokens
