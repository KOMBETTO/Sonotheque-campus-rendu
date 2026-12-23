from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "sonotheque.sqlite"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DB_PATH, schema_path: Path = SCHEMA_PATH, reset: bool = False) -> None:
    if reset and db_path.exists():
        db_path.unlink()
    sql = schema_path.read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(sql)
        conn.commit()


if __name__ == "__main__":
    init_db()
    print(f"Base initialisée : {DB_PATH}")
