from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_upgrade_creates_related_tables(tmp_path, monkeypatch):
    database_file = tmp_path / "migration-test.db"
    monkeypatch.setenv("LIBRARY_DATABASE_URL", f"sqlite:///{database_file.as_posix()}")
    project = Path(__file__).resolve().parents[1]
    config = Config(str(project / "alembic.ini"))
    config.set_main_option("script_location", str(project / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_file.as_posix()}")
    inspector = inspect(engine)
    assert {"categories", "members", "books", "alembic_version"}.issubset(inspector.get_table_names())
    assert {fk["referred_table"] for fk in inspector.get_foreign_keys("books")} == {"categories", "members"}
    engine.dispose()
