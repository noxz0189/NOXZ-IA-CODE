from __future__ import annotations

import json
import os
import sqlite3
import stat
from typing import Any


def connect() -> sqlite3.Connection:
    path = os.getenv("DATABASE_PATH", "./noxcode.sqlite3")
    connection = sqlite3.connect(path)
    if os.name == "posix" and path != ":memory:" and not path.startswith("file:"):
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def init_db() -> None:
    with connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS project_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                version INTEGER NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(project_id, version)
            )"""
        )
        legacy_projects = connection.execute(
            """SELECT projects.id, projects.payload FROM projects
               LEFT JOIN project_versions ON project_versions.project_id = projects.id
               WHERE project_versions.id IS NULL"""
        ).fetchall()
        for project in legacy_projects:
            connection.execute(
                "INSERT INTO project_versions(project_id,version,payload) VALUES(?,1,?)",
                (project["id"], project["payload"]),
            )


def _serialize(project: dict[str, Any]) -> str:
    return json.dumps(project, ensure_ascii=False)


def _record_version(connection: sqlite3.Connection, project_id: int, payload: str) -> None:
    version = connection.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 FROM project_versions WHERE project_id = ?",
        (project_id,),
    ).fetchone()[0]
    connection.execute(
        "INSERT INTO project_versions(project_id,version,payload) VALUES(?,?,?)",
        (project_id, version, payload),
    )


def create_project(project: dict[str, Any]) -> int:
    title = str(project.get("title", "Sin título")).strip()[:100] or "Sin título"
    payload = dict(project)
    payload["title"] = title
    with connect() as connection:
        cursor = connection.execute(
            "INSERT INTO projects(title,payload) VALUES(?,?)",
            (title, _serialize(payload)),
        )
        project_id = int(cursor.lastrowid)
        payload["id"] = project_id
        serialized = _serialize(payload)
        connection.execute(
            "UPDATE projects SET payload = ? WHERE id = ?",
            (serialized, project_id),
        )
        _record_version(connection, project_id, serialized)
    return project_id


def save_project(project: dict[str, Any]) -> int:
    return create_project(project)


def update_project(project_id: int, project: dict[str, Any]) -> bool:
    payload = dict(project)
    payload["id"] = project_id
    title = str(payload.get("title", "Sin título")).strip()[:100] or "Sin título"
    payload["title"] = title
    serialized = _serialize(payload)
    with connect() as connection:
        cursor = connection.execute(
            "UPDATE projects SET title = ?, payload = ? WHERE id = ?",
            (title, serialized, project_id),
        )
        if cursor.rowcount == 0:
            return False
        _record_version(connection, project_id, serialized)
    return True


def list_projects() -> list[dict[str, Any]]:
    with connect() as connection:
        rows = connection.execute(
            "SELECT id,title,created_at FROM projects ORDER BY id DESC LIMIT 100"
        ).fetchall()
        return [dict(row) for row in rows]


def get_project(project_id: int) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute(
            "SELECT id,payload FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if row is None:
            return None
        payload = json.loads(row["payload"])
        payload["id"] = row["id"]
        return payload


def list_project_versions(project_id: int) -> list[dict[str, Any]]:
    with connect() as connection:
        rows = connection.execute(
            """SELECT version,created_at FROM project_versions
               WHERE project_id = ? ORDER BY version DESC""",
            (project_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_project_version(project_id: int, version: int) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute(
            """SELECT payload FROM project_versions
               WHERE project_id = ? AND version = ?""",
            (project_id, version),
        ).fetchone()
        if row is None:
            return None
        return json.loads(row["payload"])
