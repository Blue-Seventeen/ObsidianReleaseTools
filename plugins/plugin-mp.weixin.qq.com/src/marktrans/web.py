from __future__ import annotations

from pathlib import Path
from tkinter import Tk, filedialog
from typing import Any

from flask import Flask, jsonify, request, send_file

from common.constants import MARKTRANS_ROOT, MARKTRANS_STATIC_DIR, MARKTRANS_TEMPLATE_DIR
from marktrans.integration import (
    activate_marktrans_style,
    ensure_marktrans_assets,
    get_active_marktrans_style,
    get_marktrans_db_connection,
    list_marktrans_styles,
    parse_markdown_to_ast,
    translate_marktrans_ast,
)


CURRENT_IMAGE_DIR = ""
TABLE_NAMES = {"mapping_base", "mapping_style", "mapping_rule"}
STATIC_ASSET_NAMES = {"style.css", "theme.js", "workbench.js", "styles.js", "admin.js"}


def _template_response(file_name: str):
    template_text = (MARKTRANS_TEMPLATE_DIR / file_name).read_text(encoding="utf-8")
    template_text = template_text.replace('href="/"', 'href="/docs"')
    bridge_script = """
<script>
(function () {
  var NAV_TRANSITION_KEY = "marktrans-nav-pending";

  function setLoadingState(isLoading) {
    try {
      if (!window.parent || window.parent === window) {
        return;
      }
      const shell = window.parent.document.getElementById("marktransFrameShell");
      if (!shell) {
        return;
      }
      shell.classList.toggle("is-loading", Boolean(isLoading));
    } catch (error) {
    }
  }

  function markPageEntering() {
    try {
      if (window.sessionStorage.getItem(NAV_TRANSITION_KEY) !== "1") {
        return;
      }
      document.body.classList.add("page-transition-enter");
      window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () {
          document.body.classList.remove("page-transition-enter");
          window.sessionStorage.removeItem(NAV_TRANSITION_KEY);
        });
      });
    } catch (error) {
    }
  }

  function beginPageLeave() {
    try {
      window.sessionStorage.setItem(NAV_TRANSITION_KEY, "1");
    } catch (error) {
    }
    document.body.classList.add("page-transition-leave");
    setLoadingState(true);
  }

  window.addEventListener("DOMContentLoaded", function () {
    markPageEntering();
    const navLinks = Array.from(document.querySelectorAll(".nav-link"));
    navLinks.forEach(function (link) {
      link.addEventListener("click", function (event) {
        if (
          event.defaultPrevented ||
          event.button !== 0 ||
          event.metaKey ||
          event.ctrlKey ||
          event.shiftKey ||
          event.altKey
        ) {
          return;
        }
        const href = link.getAttribute("href") || "";
        if (!href || href.charAt(0) === "#") {
          return;
        }
        beginPageLeave();
      });
    });
    window.requestAnimationFrame(function () {
      setLoadingState(false);
    });
  });

  window.addEventListener("beforeunload", function () {
    beginPageLeave();
  });
})();
</script>
"""
    template_text = template_text.replace("</body>", f"{bridge_script}\n</body>")
    return template_text, 200, {"Content-Type": "text/html; charset=utf-8"}


def _get_table_columns(connection, table_name: str) -> list[str]:
    cursor = connection.cursor()
    cursor.execute(f"PRAGMA table_info({table_name})")
    return [row[1] for row in cursor.fetchall()]


def register_marktrans_routes(app: Flask) -> None:
    ensure_marktrans_assets()

    @app.get("/workbench")
    def marktrans_workbench():
        return _template_response("index.html")

    @app.get("/docs")
    def marktrans_docs():
        return _template_response("docs.html")

    @app.get("/docs/en")
    def marktrans_docs_en():
        return _template_response("docs_en.html")

    @app.get("/styles")
    def marktrans_styles_page():
        return _template_response("styles.html")

    @app.get("/admin")
    def marktrans_admin_page():
        return _template_response("admin.html")

    @app.get("/api/style/list")
    def marktrans_style_list():
        return jsonify(list_marktrans_styles())

    @app.get("/api/style/active")
    def marktrans_style_active():
        return jsonify(get_active_marktrans_style() or {})

    @app.post("/api/style/activate")
    def marktrans_activate_style():
        data = request.get_json(silent=True) or {}
        style_id = data.get("id")
        if style_id is None:
            return jsonify({"error": "Style id required"}), 400
        try:
            active_style = activate_marktrans_style(int(style_id))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404
        return jsonify({"success": True, "active_style": active_style})

    @app.post("/api/style/clone")
    def marktrans_clone_style():
        data = request.get_json(silent=True) or {}
        base_style_id = data.get("base_style_id")
        style_name = str(data.get("style_name") or "").strip()
        if not base_style_id or not style_name:
            return jsonify({"error": "base_style_id and style_name required"}), 400

        connection = get_marktrans_db_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "INSERT INTO mapping_style (style_name, is_active, is_deletable, remark) VALUES (?, 1, 1, ?)",
                (style_name, f"Cloned from {base_style_id}"),
            )
            new_style_id = cursor.lastrowid
            cursor.execute("UPDATE mapping_style SET is_active = 0 WHERE id <> ?", (new_style_id,))
            cursor.execute(
                """
                SELECT style_rule_name, ast_input, matching_rule, html_output, render_name, weight
                FROM mapping_rule
                WHERE style_id = ?
                ORDER BY id ASC
                """,
                (base_style_id,),
            )
            base_rules = cursor.fetchall()
            for rule in base_rules:
                original_name = rule["style_rule_name"]
                cursor.execute(
                    """
                    INSERT INTO mapping_rule (style_id, style_rule_name, ast_input, matching_rule, html_output, render_name, weight)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_style_id,
                        original_name,
                        rule["ast_input"],
                        rule["matching_rule"],
                        rule["html_output"],
                        rule["render_name"],
                        rule["weight"],
                    ),
                )
            connection.commit()
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500
        finally:
            connection.close()

        return jsonify({"success": True, "id": new_style_id})

    @app.get("/api/db/tables")
    def marktrans_db_tables():
        return jsonify(sorted(TABLE_NAMES))

    @app.post("/api/db/query")
    def marktrans_run_db_query():
        data = request.get_json(silent=True) or {}
        sql = str(data.get("sql") or "").strip()
        if not sql:
            return jsonify({"error": "SQL is required"}), 400

        sql_lower = sql.lower().strip().rstrip(";")
        if not (sql_lower.startswith("select ") or sql_lower.startswith("pragma ")):
            return jsonify({"error": "Only SELECT and PRAGMA queries are allowed"}), 400
        if ";" in sql_lower:
            return jsonify({"error": "Only a single query statement is allowed"}), 400

        connection = get_marktrans_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(sql)
            rows = [dict(row) for row in cursor.fetchall()]
            columns = [item[0] for item in (cursor.description or [])]
        except Exception as exc:
            return jsonify({"error": str(exc)}), 400
        finally:
            connection.close()

        return jsonify({"columns": columns, "rows": rows})

    @app.get("/api/db/<table_name>")
    def marktrans_get_table_data(table_name: str):
        if table_name not in TABLE_NAMES:
            return jsonify({"error": "Invalid table"}), 400

        connection = get_marktrans_db_connection()
        try:
            columns = _get_table_columns(connection, table_name)
            sort_by = request.args.get("sort_by")
            order = str(request.args.get("order") or "asc").lower()
            if order not in {"asc", "desc"}:
                order = "asc"

            query = f"SELECT * FROM {table_name}"
            if sort_by and sort_by in columns:
                query += f" ORDER BY {sort_by} {order.upper()}"
            elif table_name == "mapping_base":
                query += " ORDER BY weight DESC"
            elif table_name == "mapping_rule":
                query += " ORDER BY style_id ASC, weight DESC"

            cursor = connection.cursor()
            cursor.execute(query)
            rows = [dict(row) for row in cursor.fetchall()]
        finally:
            connection.close()

        return jsonify(rows)

    @app.post("/api/db/<table_name>")
    def marktrans_add_table_row(table_name: str):
        if table_name not in TABLE_NAMES:
            return jsonify({"error": "Invalid table"}), 400

        data = request.get_json(silent=True) or {}
        connection = get_marktrans_db_connection()
        try:
            valid_columns = set(_get_table_columns(connection, table_name))
            payload = {key: value for key, value in data.items() if key in valid_columns}
            keys = list(payload.keys())
            values = [payload[key] for key in keys]
            placeholders = ", ".join(["?"] * len(keys))
            columns = ", ".join(keys)

            cursor = connection.cursor()
            cursor.execute(f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})", values)
            connection.commit()
            new_id = cursor.lastrowid
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500
        finally:
            connection.close()

        return jsonify({"success": True, "id": new_id})

    @app.post("/api/db/<table_name>/delete")
    def marktrans_delete_table_row(table_name: str):
        if table_name not in TABLE_NAMES:
            return jsonify({"error": "Invalid table"}), 400

        data = request.get_json(silent=True) or {}
        connection = get_marktrans_db_connection()
        cursor = connection.cursor()
        try:
            if table_name == "mapping_rule":
                row_id = data.get("id")
                if row_id is not None:
                    cursor.execute("DELETE FROM mapping_rule WHERE id = ?", (row_id,))
                else:
                    style_id = data.get("style_id")
                    style_rule_name = data.get("style_rule_name")
                    cursor.execute(
                        "DELETE FROM mapping_rule WHERE style_id = ? AND style_rule_name = ?",
                        (style_id, style_rule_name),
                    )
            elif table_name == "mapping_style":
                row_id = data.get("id")
                if row_id is None:
                    return jsonify({"error": "Style id required"}), 400
                if int(row_id) == 1:
                    return jsonify({"error": "Default system style cannot be deleted"}), 400
                cursor.execute("SELECT id, is_active FROM mapping_style WHERE id = ? LIMIT 1", (row_id,))
                style_row = cursor.fetchone()
                if style_row is None:
                    return jsonify({"error": "Record not found"}), 404
                was_active = int(style_row["is_active"] or 0) == 1
                cursor.execute("DELETE FROM mapping_rule WHERE style_id = ?", (row_id,))
                cursor.execute("DELETE FROM mapping_style WHERE id = ?", (row_id,))
                if was_active:
                    cursor.execute("UPDATE mapping_style SET is_active = 0")
                    cursor.execute("UPDATE mapping_style SET is_active = 1 WHERE id = 1")
            else:
                row_id = data.get("id")
                cursor.execute(f"DELETE FROM {table_name} WHERE id = ?", (row_id,))

            connection.commit()
            if cursor.rowcount == 0:
                return jsonify({"error": "Record not found"}), 404
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500
        finally:
            connection.close()

        return jsonify({"success": True})

    @app.post("/api/db/<table_name>/update")
    def marktrans_update_table_row(table_name: str):
        if table_name not in TABLE_NAMES:
            return jsonify({"error": "Invalid table"}), 400

        data = request.get_json(silent=True) or {}
        updates = dict(data.get("updates", {}))
        if not updates:
            return jsonify({"error": "No updates provided"}), 400
        if table_name == "mapping_rule":
            updates.pop("id", None)
            if not updates:
                return jsonify({"error": "No updatable fields provided"}), 400

        connection = get_marktrans_db_connection()
        try:
            valid_columns = set(_get_table_columns(connection, table_name))
            updates = {key: value for key, value in updates.items() if key in valid_columns}
            set_clause = ", ".join(f"{key}=?" for key in updates.keys())
            values = list(updates.values())
            cursor = connection.cursor()
            if table_name == "mapping_rule":
                row_id = data.get("id")
                if row_id is not None:
                    values.append(row_id)
                    cursor.execute(f"UPDATE {table_name} SET {set_clause} WHERE id = ?", values)
                else:
                    style_id = data.get("style_id")
                    style_rule_name = data.get("style_rule_name")
                    values.append(style_id)
                    values.append(style_rule_name)
                    cursor.execute(
                        f"UPDATE {table_name} SET {set_clause} WHERE style_id = ? AND style_rule_name = ?",
                        values,
                    )
            else:
                row_id = data.get("id")
                values.append(row_id)
                cursor.execute(f"UPDATE {table_name} SET {set_clause} WHERE id = ?", values)
            connection.commit()
            if cursor.rowcount == 0:
                return jsonify({"error": "Record not found"}), 404
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500
        finally:
            connection.close()

        return jsonify({"success": True})

    @app.post("/api/path/pick")
    def marktrans_pick_local_path():
        data = request.get_json(silent=True) or {}
        picker = str(data.get("picker") or "").strip().lower()

        try:
            root = Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            if picker == "file":
                file_path = filedialog.askopenfilename(
                    title="Choose Markdown file",
                    filetypes=[("Markdown Files", "*.md *.markdown *.txt"), ("All Files", "*.*")],
                )
                root.destroy()
                return jsonify({"kind": "file" if file_path else "none", "path": file_path or ""})
            if picker == "folder":
                folder_path = filedialog.askdirectory(title="Choose attachment directory")
                root.destroy()
                return jsonify({"kind": "folder" if folder_path else "none", "path": folder_path or ""})
            file_path = filedialog.askopenfilename(
                title="Choose Markdown file",
                filetypes=[("Markdown Files", "*.md *.markdown *.txt"), ("All Files", "*.*")],
            )
            if file_path:
                root.destroy()
                return jsonify({"kind": "file", "path": file_path})
            folder_path = filedialog.askdirectory(title="Choose attachment directory")
            root.destroy()
            return jsonify({"kind": "folder" if folder_path else "none", "path": folder_path or ""})
        except Exception as exc:
            return jsonify({"error": str(exc)}), 500

    @app.post("/api/translate")
    def marktrans_translate():
        global CURRENT_IMAGE_DIR

        data = request.get_json(silent=True) or {}
        markdown_text = str(data.get("content") or "")
        file_path = str(data.get("filePath") or "").strip()
        image_dir = str(data.get("imageDir") or "").strip()
        style_id = int(data.get("styleId") or 0)
        loaded_content = None

        if file_path:
            resolved_file_path = Path(file_path)
            if not resolved_file_path.exists():
                return jsonify({"error": f"Markdown file does not exist: {file_path}"}), 400
            markdown_text = resolved_file_path.read_text(encoding="utf-8")
            loaded_content = markdown_text
            if not image_dir:
                image_dir = str(resolved_file_path.resolve().parent)

        if image_dir and Path(image_dir).is_dir():
            CURRENT_IMAGE_DIR = image_dir

        try:
            ast_tokens = parse_markdown_to_ast(
                markdown_text,
                attachment_directory_path=CURRENT_IMAGE_DIR or image_dir,
            )
            html_content = translate_marktrans_ast(ast_tokens, style_id=style_id)
        except Exception as exc:
            return jsonify({"error": str(exc)}), 400

        response_data: dict[str, Any] = {"html": html_content, "ast": ast_tokens}
        if loaded_content is not None:
            response_data["loadedContent"] = loaded_content
        return jsonify(response_data)

    @app.get("/doc/images/<path:filename>")
    def marktrans_doc_image(filename: str):
        file_path = MARKTRANS_ROOT / "doc" / "images" / filename
        if file_path.exists() and file_path.is_file():
            return send_file(file_path)
        return "File not found", 404

    @app.get("/style.css")
    @app.get("/theme.js")
    @app.get("/workbench.js")
    @app.get("/styles.js")
    @app.get("/admin.js")
    def marktrans_static_asset():
        file_name = request.path.lstrip("/")
        return send_file(MARKTRANS_STATIC_DIR / file_name)

    @app.get("/<path:filename>")
    def marktrans_local_asset(filename: str):
        requested_file = filename.strip()
        if requested_file in STATIC_ASSET_NAMES:
            return send_file(MARKTRANS_STATIC_DIR / requested_file)

        if CURRENT_IMAGE_DIR:
            image_candidate = Path(CURRENT_IMAGE_DIR) / requested_file
            if image_candidate.exists() and image_candidate.is_file():
                return send_file(image_candidate)

        absolute_candidate = Path(requested_file)
        if absolute_candidate.exists() and absolute_candidate.is_file():
            return send_file(absolute_candidate)

        return "File not found", 404
