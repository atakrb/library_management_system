# Veritabanı bağlantı ve kurulum modülü

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "library.db"
SCHEMA_PATH = BASE_DIR / "sql" / "01_schema.sql"
SEED_PATH = BASE_DIR / "sql" / "02_sample_data.sql"

REQUIRED_TABLES = {
    "authors",
    "categories",
    "books",
    "members",
    "staff",
    "loans",
    "reservations",
    "fines",
}


class DatabaseError(Exception):
    # Özel veritabanı hata sınıfı
    pass


def _utf8_fold(text: str) -> str:
    # Türkçe İ/I/ı ve Almanca ß dahil UTF-8 harf normalizasyonu
    return text.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()


def _utf8_like(pattern: str, value: str | None) -> int:
    # SQLite LIKE için UTF-8 büyük-küçük harf duyarsız eşleştirme
    if value is None:
        return 0
    return int(_utf8_fold(pattern.strip("%")) in _utf8_fold(value))


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    # SQLite bağlantısı aç, yabancı anahtarları ve UTF-8 LIKE'ı etkinleştir
    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.create_function("LIKE", 2, _utf8_like)
        return conn
    except sqlite3.Error as err:
        raise DatabaseError(f"Database connection failed: {err}") from err


def _tables_exist(conn: sqlite3.Connection) -> bool:
    # Gerekli 8 tablonun varlığını denetle
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%';"
        )
        existing = {row["name"] for row in cursor.fetchall()}
        return REQUIRED_TABLES.issubset(existing)
    finally:
        if cursor is not None:
            cursor.close()


def _run_sql_file(conn: sqlite3.Connection, path: Path) -> None:
    # Harici SQL dosyasını çalıştır
    if not path.exists():
        raise DatabaseError(f"SQL file not found: {path}")
    conn.executescript(path.read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = ON;")


def initialize_database(force_reset: bool = False) -> dict:
    # Veritabanını oluştur veya mevcut veritabanına bağlan
    conn = None
    try:
        existed = DB_PATH.exists()
        conn = get_connection()
        ready = _tables_exist(conn) if existed else False

        if force_reset or not existed or not ready:
            _run_sql_file(conn, SCHEMA_PATH)
            _run_sql_file(conn, SEED_PATH)
            conn.commit()
            status = "reset" if force_reset else "initialized"
        else:
            status = "connected"

        fk_on = bool(conn.execute("PRAGMA foreign_keys;").fetchone()[0])
        return {
            "status": status,
            "db_name": DB_PATH.name,
            "foreign_keys": fk_on,
            "table_count": len(REQUIRED_TABLES),
        }
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Database initialization error: {err}") from err
    finally:
        if conn is not None:
            conn.close()
