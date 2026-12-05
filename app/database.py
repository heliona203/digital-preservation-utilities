"""Local administrative registry. This is not a forensic audit trail."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone

def utc():
    return datetime.now(timezone.utc).isoformat()

class Registry:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS cases (
                number TEXT PRIMARY KEY COLLATE NOCASE, name TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS acquisitions (
                case_number TEXT REFERENCES cases(number), number INTEGER,
                url TEXT, description TEXT, scope TEXT, prepared TEXT,
                status TEXT, package TEXT, PRIMARY KEY(case_number, number));
            CREATE TABLE IF NOT EXISTS events (
                case_number TEXT, number INTEGER, time TEXT, detail TEXT);
            """)

    @contextmanager
    def connect(self):
        # Close connections even when an operation fails.
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def cases(self):
        with self.connect() as db:
            return db.execute("SELECT number,name FROM cases ORDER BY number").fetchall()

    def add_case(self, number, name):
        with self.connect() as db:
            db.execute("INSERT INTO cases VALUES (?,?)", (number,name))

    def get(self, key, default=""):
        with self.connect() as db:
            row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return row[0] if row else default

    def set(self, key, value):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key,value))

    def reserve(self, case, url, description, scope):
        # Serialize allocation so two instances cannot reserve the same ID.
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            number = db.execute("SELECT COALESCE(MAX(number),0)+1 FROM acquisitions WHERE case_number=?", (case,)).fetchone()[0]
            db.execute("INSERT INTO acquisitions VALUES (?,?,?,?,?,?,?,?)",
                       (case,number,url,description,scope,utc(),"Reserved",""))
            return number

    def status(self, case, number, status, package=None):
        with self.connect() as db:
            db.execute("UPDATE acquisitions SET status=?, package=COALESCE(?,package) WHERE case_number=? AND number=?",
                       (status,package,case,number))
            db.execute("INSERT INTO events VALUES (?,?,?,?)",(case,number,utc(),status))

    def rows(self, case):
        with self.connect() as db:
            return db.execute("SELECT number,description,status,package FROM acquisitions WHERE case_number=? ORDER BY number",(case,)).fetchall()
