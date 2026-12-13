import json
import os
import stat
import sqlite3

from app import db


def test_existing_project_database_migrates_with_initial_version(tmp_path, monkeypatch):
    database_path = tmp_path / "legacy.sqlite3"
    monkeypatch.setenv("DATABASE_PATH", str(database_path))
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """CREATE TABLE projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            "INSERT INTO projects(title,payload) VALUES(?,?)",
            ("Legacy", json.dumps({"title": "Legacy", "story": "Existing story"})),
        )

    db.init_db()

    versions = db.list_project_versions(1)
    assert len(versions) == 1
    assert versions[0]["version"] == 1
    assert db.get_project_version(1, 1)["story"] == "Existing story"
    if os.name == "posix":
        assert stat.S_IMODE(database_path.stat().st_mode) == 0o600
