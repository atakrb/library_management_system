# Veritabanı bağlantı, oturum (context manager) ve kurulum modülü

import os
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = (
    Path(os.environ["LIBRARY_DB_PATH"])
    if os.environ.get("LIBRARY_DB_PATH")
    else BASE_DIR / "library.db"
)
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

_NO_ESCAPE = object()


class DatabaseError(Exception):
    # Özel veritabanı hata sınıfı
    pass


def format_integrity_error(err: sqlite3.IntegrityError) -> str:
    # SQLite bütünlük hatasını okunabilir mesaja çevir
    msg = str(err)
    lower = msg.lower()
    if "foreign key constraint failed" in lower:
        return "Foreign key constraint violated: record is referenced by another table."
    if "unique constraint failed" in lower:
        return f"Duplicate record error: {msg}"
    if "check constraint failed" in lower:
        return f"Check constraint violated: {msg}"
    return f"Integrity error: {msg}"


def _utf8_fold(text: str) -> str:
    # Türkçe İ/I/ı ve Almanca ß dahil UTF-8 harf normalizasyonu
    return text.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()


@lru_cache(maxsize=256)
def _compile_like_pattern(pattern: str, escape: str | None = None) -> re.Pattern[str]:
    # SQL LIKE desenini (% ve _ jokerleri ile ESCAPE desteği) UTF-8 uyumlu düzenli ifadeye derle
    if escape is not None and len(escape) != 1:
        raise sqlite3.OperationalError("ESCAPE expression must be a single character")

    regex_parts: list[str] = []
    literal_buf: list[str] = []

    def flush_literals() -> None:
        if literal_buf:
            regex_parts.append(re.escape(_utf8_fold("".join(literal_buf))))
            literal_buf.clear()

    i = 0
    length = len(pattern)
    while i < length:
        ch = pattern[i]
        if escape is not None and ch == escape:
            if i + 1 >= length:
                raise sqlite3.OperationalError("ESCAPE character must be followed by a character")
            literal_buf.append(pattern[i + 1])
            i += 2
            continue
        if ch == "%":
            flush_literals()
            regex_parts.append(".*")
        elif ch == "_":
            flush_literals()
            regex_parts.append(".")
        else:
            literal_buf.append(ch)
        i += 1

    flush_literals()
    return re.compile("".join(regex_parts), re.DOTALL)


def _utf8_like(pattern: object, value: object, escape: object = _NO_ESCAPE) -> int:
    # SQLite standart LIKE operatörü için % ve _ jokerlerini koruyan UTF-8 harf duyarsız eşleştirme
    if pattern is None or value is None or escape is None:
        return 0
    esc_str = None if escape is _NO_ESCAPE else str(escape)
    compiled = _compile_like_pattern(str(pattern), esc_str)
    return int(compiled.fullmatch(_utf8_fold(str(value))) is not None)


def _resolve_db_target(db_path: Path | str | None = None) -> Path | str:
    # Çağrı anındaki aktif DB_PATH değerini çöz (testlerde geçici DB yönlendirmesi için güvenli)
    target = DB_PATH if db_path is None else db_path
    return ":memory:" if str(target) == ":memory:" else Path(target)


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    # SQLite bağlantısı aç, yabancı anahtarları ve UTF-8 SQL fonksiyonlarını etkinleştir
    target = _resolve_db_target(db_path)
    try:
        conn = sqlite3.connect(str(target))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.create_function("LIKE", 2, _utf8_like, deterministic=True)
        conn.create_function("LIKE", 3, _utf8_like, deterministic=True)
        return conn
    except sqlite3.Error as err:
        raise DatabaseError(f"Database connection failed: {err}") from err


def _safe_rollback(conn: sqlite3.Connection | None) -> None:
    # Hata durumunda güvenli rollback uygula
    if conn is not None:
        try:
            conn.rollback()
        except sqlite3.Error:
            pass


@contextmanager
def get_cursor(
    commit: bool = False,
    db_path: Path | str | None = None,
) -> Iterator[sqlite3.Cursor]:
    # Bağlantı, yabancı anahtar, commit/rollback ve kapatma işlemlerini yöneten bağlam yöneticisi
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        yield cursor
        if commit:
            conn.commit()
    except DatabaseError:
        _safe_rollback(conn)
        raise
    except sqlite3.IntegrityError as err:
        _safe_rollback(conn)
        raise DatabaseError(format_integrity_error(err)) from err
    except sqlite3.Error as err:
        _safe_rollback(conn)
        raise DatabaseError(f"Database error: {err}") from err
    except BaseException:
        _safe_rollback(conn)
        raise
    finally:
        cursor.close()
        conn.close()


def _tables_exist(conn_or_cursor: sqlite3.Connection | sqlite3.Cursor) -> bool:
    # Gerekli 8 tablonun varlığını denetle
    rows = conn_or_cursor.execute(
        r"SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite\_%' ESCAPE '\';"
    ).fetchall()
    existing = {row["name"] for row in rows}
    return REQUIRED_TABLES.issubset(existing)


def _run_sql_file(conn: sqlite3.Connection, path: Path) -> None:
    # Harici SQL dosyasını çalıştır ve yabancı anahtar kısıtını koru
    if not path.exists():
        raise DatabaseError(f"SQL file not found: {path}")
    conn.executescript(path.read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = ON;")


def initialize_database(
    force_reset: bool = False,
    db_path: Path | str | None = None,
) -> dict:
    # Veritabanını oluştur veya mevcut veritabanına bağlan
    target = _resolve_db_target(db_path)
    is_memory = target == ":memory:"
    existed = False if is_memory else Path(target).exists()

    try:
        with get_cursor(commit=True, db_path=target) as cursor:
            conn = cursor.connection
            ready = _tables_exist(cursor) if existed else False

            if force_reset or not existed or not ready:
                _run_sql_file(conn, SCHEMA_PATH)
                _run_sql_file(conn, SEED_PATH)
                status = "reset" if force_reset else "initialized"
            else:
                status = "connected"

            fk_on = bool(cursor.execute("PRAGMA foreign_keys;").fetchone()[0])
            return {
                "status": status,
                "db_name": ":memory:" if is_memory else Path(target).name,
                "foreign_keys": fk_on,
                "table_count": len(REQUIRED_TABLES),
            }
    except DatabaseError as err:
        if str(err).startswith(("Database initialization error:", "SQL file not found:")):
            raise
        raise DatabaseError(f"Database initialization error: {err}") from err
