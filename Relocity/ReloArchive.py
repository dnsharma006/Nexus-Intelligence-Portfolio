import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class ArchiveItem:
    id: int
    title: str
    item_type: str
    content: str
    collection: str
    tags: str
    created_at: str


class ReloArchive:
    def __init__(self, package_dir: str | Path, db_name: str = "relo_archive.sqlite3"):
        self.database_path = Path(package_dir) / db_name
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        return sqlite3.connect(str(self.database_path))

    def _initialize(self):
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS archive_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    item_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    collection TEXT NOT NULL,
                    tags TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS collections (name TEXT PRIMARY KEY, created_at TEXT NOT NULL)"
            )
            now = datetime.now().isoformat()
            connection.executemany(
                "INSERT OR IGNORE INTO collections(name, created_at) VALUES (?, ?)",
                [
                    ("Reading notes", now),
                    ("Vocabulary", now),
                    ("Research", now),
                    ("Saved passages", now),
                ],
            )

    def add_item(self, title: str, content: str, item_type: str = "note",
                 collection: str = "Reading notes", tags: str = "") -> int:
        title = title.strip() or "Untitled"
        content = content.strip()
        if not content:
            raise ValueError("Archive content cannot be empty.")
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO archive_items(title, item_type, content, collection, tags, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, item_type, content, collection, tags, datetime.now().isoformat()),
            )
            connection.execute(
                "INSERT OR IGNORE INTO collections(name, created_at) VALUES (?, ?)",
                (collection, datetime.now().isoformat()),
            )
            return int(cursor.lastrowid)

    def add_file(self, file_path: str, collection: str = "Research") -> int:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(file_path)
        content = path.read_text(encoding="utf-8", errors="replace")
        return self.add_item(path.name, content, "file", collection, "imported-file")

    def list_items(self, collection: str | None = None, limit: int = 100):
        query = "SELECT id, title, item_type, content, collection, tags, created_at FROM archive_items"
        parameters = []
        if collection:
            query += " WHERE collection = ?"
            parameters.append(collection)
        query += " ORDER BY created_at DESC LIMIT ?"
        parameters.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [ArchiveItem(*row) for row in rows]

    def search(self, query: str, limit: int = 100):
        term = f"%{query.strip()}%"
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, title, item_type, content, collection, tags, created_at
                FROM archive_items
                WHERE title LIKE ? OR content LIKE ? OR tags LIKE ? OR collection LIKE ?
                ORDER BY created_at DESC LIMIT ?
                """,
                (term, term, term, term, limit),
            ).fetchall()
        return [ArchiveItem(*row) for row in rows]

    def delete_item(self, item_id: int) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM archive_items WHERE id = ?", (item_id,))

    def list_collections(self):
        with self._connect() as connection:
            rows = connection.execute("SELECT name FROM collections ORDER BY name").fetchall()
        return [row[0] for row in rows]
