"""EcoCycle local backend: Python standard library + SQLite.
Run with: python app.py
"""
from __future__ import annotations

import json
import mimetypes
import os
import re
import sqlite3
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "ecocycle.sqlite3"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8000"))
ALLOWED_COLLECTIONS = {"accounts", "pickups", "notifs", "txns", "withdrawals", "redemptions", "flags", "config"}


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS records (
                collection TEXT NOT NULL,
                doc_id TEXT NOT NULL,
                payload TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (collection, doc_id)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_records_collection ON records(collection)")


class EcoCycleHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} {fmt % args}")

    def send_json(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid Content-Length")
        if length <= 0:
            raise ValueError("Request body is empty")
        if length > 12 * 1024 * 1024:
            raise ValueError("Request body is too large (12 MB limit)")
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Request body must be valid JSON")

    @staticmethod
    def valid_collection(name):
        return name in ALLOWED_COLLECTIONS

    def do_GET(self):
        parsed = urlparse(self.path)
        parts = [unquote(x) for x in parsed.path.strip("/").split("/") if x]
        if parsed.path == "/api/health":
            return self.send_json(200, {"ok": True, "app": "EcoCycle", "database": "SQLite"})
        if len(parts) == 3 and parts[0:1] == ["api"] and parts[1] == "collections":
            collection = parts[2]
            if not self.valid_collection(collection) or collection == "config":
                return self.send_json(404, {"error": "Unknown collection"})
            with connect() as conn:
                rows = conn.execute("SELECT doc_id, payload FROM records WHERE collection=? ORDER BY rowid", (collection,)).fetchall()
            docs = [{"id": row["doc_id"], "data": json.loads(row["payload"])} for row in rows]
            return self.send_json(200, {"docs": docs})
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "doc":
            collection, doc_id = parts[2], parts[3]
            if not self.valid_collection(collection):
                return self.send_json(404, {"error": "Unknown collection"})
            with connect() as conn:
                row = conn.execute("SELECT payload FROM records WHERE collection=? AND doc_id=?", (collection, doc_id)).fetchone()
            if row is None:
                return self.send_json(200, {"exists": False})
            return self.send_json(200, {"exists": True, "data": json.loads(row["payload"])})
        return super().do_GET()

    def do_PUT(self):
        parsed = urlparse(self.path)
        parts = [unquote(x) for x in parsed.path.strip("/").split("/") if x]
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "collections":
            collection, doc_id = parts[2], parts[3]
        elif len(parts) == 4 and parts[0] == "api" and parts[1] == "doc":
            collection, doc_id = parts[2], parts[3]
        else:
            return self.send_json(404, {"error": "Unknown API endpoint"})
        if not self.valid_collection(collection) or not doc_id or len(doc_id) > 180:
            return self.send_json(400, {"error": "Invalid collection or record ID"})
        try:
            value = self.read_json()
            payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            updated = datetime.now(timezone.utc).isoformat()
            with connect() as conn:
                conn.execute("""
                    INSERT INTO records(collection, doc_id, payload, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(collection, doc_id) DO UPDATE SET
                        payload=excluded.payload, updated_at=excluded.updated_at
                """, (collection, doc_id, payload, updated))
            return self.send_json(200, {"ok": True, "collection": collection, "id": doc_id})
        except ValueError as exc:
            return self.send_json(400, {"error": str(exc)})
        except sqlite3.Error as exc:
            return self.send_json(500, {"error": "SQLite error: " + str(exc)})

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), EcoCycleHandler)
    print("\n♻️  EcoCycle is running")
    print(f"   Website: http://{HOST}:{PORT}")
    print(f"   API:     http://{HOST}:{PORT}/api/health")
    print(f"   SQLite:  {DB_PATH}")
    print("   Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping EcoCycle...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
