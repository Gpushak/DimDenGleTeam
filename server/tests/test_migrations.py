import sqlite3
from contextlib import closing

import pytest

from app import migrations
from app.main import SCHEMA_PATH


def test_unversioned_database_preserves_data():
    with closing(sqlite3.connect(":memory:")) as db:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        db.executescript(schema)
        db.execute("INSERT INTO box_type(box_type_name) VALUES ('Shelf')")
        db.execute("PRAGMA user_version = 0")
        migrations.apply_schema(db, schema)
        assert migrations.get_version(db) == 1
        assert db.execute("SELECT box_type_name FROM box_type").fetchone() == ("Shelf",)


def test_no_silent_version_changes(monkeypatch):
    with closing(sqlite3.connect(":memory:")) as db:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        migrations.apply_schema(db, schema)
        monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
        with pytest.raises(RuntimeError, match="Missing migration"):
            migrations.apply_schema(db, schema)
        assert migrations.get_version(db) == 1
        db.execute("PRAGMA user_version = 3")
        with pytest.raises(RuntimeError, match="newer schema"):
            migrations.apply_schema(db, schema)
