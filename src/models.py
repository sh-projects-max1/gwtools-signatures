"""Signature template + settings storage (SQLite).

A trimmed, SQLite-flavoured port of the GKE app's models.py — only the
signature_templates and settings tables are needed here.
"""
from dataclasses import dataclass

from db import cursor


@dataclass
class Template:
    id: int
    name: str
    html_body: str
    is_active: bool


def _to_template(row) -> Template:
    return Template(id=row[0], name=row[1], html_body=row[2], is_active=bool(row[3]))


def init_db():
    with cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS signature_templates (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                html_body  TEXT NOT NULL,
                is_active  INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )


# ---------------------------------------------------------------------------
# Signature templates
# ---------------------------------------------------------------------------

def list_templates() -> list[Template]:
    with cursor() as cur:
        cur.execute(
            "SELECT id, name, html_body, is_active FROM signature_templates ORDER BY id"
        )
        return [_to_template(r) for r in cur.fetchall()]


def get_template(template_id: int) -> Template | None:
    with cursor() as cur:
        cur.execute(
            "SELECT id, name, html_body, is_active FROM signature_templates WHERE id = ?",
            (template_id,),
        )
        row = cur.fetchone()
        return _to_template(row) if row else None


def get_active_template() -> Template | None:
    with cursor() as cur:
        cur.execute(
            "SELECT id, name, html_body, is_active FROM signature_templates "
            "WHERE is_active = 1 LIMIT 1"
        )
        row = cur.fetchone()
        return _to_template(row) if row else None


def create_template(name: str, html_body: str) -> Template:
    with cursor() as cur:
        cur.execute(
            "INSERT INTO signature_templates (name, html_body) VALUES (?, ?)",
            (name, html_body),
        )
        new_id = cur.lastrowid
        cur.execute(
            "SELECT id, name, html_body, is_active FROM signature_templates WHERE id = ?",
            (new_id,),
        )
        return _to_template(cur.fetchone())


def update_template(template_id: int, name: str, html_body: str):
    with cursor() as cur:
        cur.execute(
            "UPDATE signature_templates SET name = ?, html_body = ?, "
            "updated_at = datetime('now') WHERE id = ?",
            (name, html_body, template_id),
        )


def set_active(template_id: int):
    with cursor() as cur:
        cur.execute("UPDATE signature_templates SET is_active = 0")
        cur.execute(
            "UPDATE signature_templates SET is_active = 1, updated_at = datetime('now') "
            "WHERE id = ?",
            (template_id,),
        )


def delete_template(template_id: int):
    with cursor() as cur:
        cur.execute("DELETE FROM signature_templates WHERE id = ?", (template_id,))


# ---------------------------------------------------------------------------
# Settings (kept for forward compatibility; unused by the current UI)
# ---------------------------------------------------------------------------

def get_setting(key: str, default: str = "") -> str:
    with cursor() as cur:
        cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cur.fetchone()
        return row[0] if row else default


def set_setting(key: str, value: str):
    with cursor() as cur:
        cur.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
