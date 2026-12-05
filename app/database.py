"""Administrative SQLite registry, not an immutable forensic audit trail."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

def utc():
    return datetime.now(timezone.utc).isoformat()

class Registry:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def _initialize(self):
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS cases (
                    number TEXT PRIMARY KEY COLLATE NOCASE, name TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    case_number TEXT, number INTEGER, time TEXT, detail TEXT);
                CREATE TABLE IF NOT EXISTS packages (
                    case_number TEXT NOT NULL REFERENCES cases(number),
                    number INTEGER NOT NULL, prepared TEXT NOT NULL,
                    status TEXT NOT NULL, path TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY(case_number, number));
            """)
            existing = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='acquisitions'").fetchone()
        if not existing:
            with self.connect() as db:
                db.execute("""CREATE TABLE acquisitions (
                    case_number TEXT REFERENCES cases(number), number INTEGER,
                    url TEXT, prepared TEXT, status TEXT, package TEXT,
                    PRIMARY KEY(case_number, number))""")
            return
        with self.connect() as db:
            columns = [row[1] for row in db.execute("PRAGMA table_info(acquisitions)")]
        if "description" not in columns and "scope" not in columns:
            return
        backup = self.path.with_name(self.path.name + ".pre-simplification.bak")
        if backup.exists():
            backup = self.path.with_name(self.path.name + "." +
                datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".bak")
        source = sqlite3.connect(self.path)
        try:
            destination = sqlite3.connect(backup)
            try: source.backup(destination)
            finally: destination.close()
        finally: source.close()
        with self.connect() as db:
            db.execute("""CREATE TABLE acquisitions_new (
                case_number TEXT REFERENCES cases(number), number INTEGER,
                url TEXT, prepared TEXT, status TEXT, package TEXT,
                PRIMARY KEY(case_number, number))""")
            db.execute("""INSERT INTO acquisitions_new
                (case_number,number,url,prepared,status,package)
                SELECT case_number,number,url,prepared,status,package FROM acquisitions""")
            db.execute("DROP TABLE acquisitions")
            db.execute("ALTER TABLE acquisitions_new RENAME TO acquisitions")

    def cases(self):
        with self.connect() as db:
            return db.execute("SELECT number,name FROM cases ORDER BY number").fetchall()

    def add_case(self, number, name):
        with self.connect() as db:
            db.execute("INSERT INTO cases VALUES (?,?)", (number, name))

    def get(self, key, default=""):
        with self.connect() as db:
            row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return row[0] if row else default

    def set(self, key, value):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, value))

    def reserve(self, case, url):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            number = db.execute("SELECT COALESCE(MAX(number),0)+1 FROM acquisitions WHERE case_number=?", (case,)).fetchone()[0]
            db.execute("""INSERT INTO acquisitions
                (case_number,number,url,prepared,status,package) VALUES (?,?,?,?,?,?)""",
                (case,number,url,utc(),"Reserved",""))
            return number

    def reserve_batch(self, case, urls):
        """Atomically allocate unique acquisition and package IDs; never reuse."""
        if not urls or len(urls) != len(set(urls)):
            raise ValueError("Provide at least one distinct URL")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            p = db.execute("SELECT COALESCE(MAX(number),0)+1 FROM packages WHERE case_number=?", (case,)).fetchone()[0]
            number = db.execute("SELECT COALESCE(MAX(number),0)+1 FROM acquisitions WHERE case_number=?", (case,)).fetchone()[0]
            db.execute("INSERT INTO packages VALUES (?,?,?,?,?)", (case,p,utc(),"Reserved",""))
            acquisitions = []
            for url in urls:
                db.execute("INSERT INTO acquisitions VALUES (?,?,?,?,?,?)", (case,number,url,utc(),"Reserved",""))
                acquisitions.append((number,url))
                number += 1
            return f"PKG-{p:03d}", acquisitions

    def package_status(self, case, package_id, status, path=""):
        number = int(package_id.removeprefix("PKG-"))
        with self.connect() as db:
            db.execute("UPDATE packages SET status=?,path=? WHERE case_number=? AND number=?",
                       (status,path,case,number))

    def status(self, case, number, status, package=None):
        with self.connect() as db:
            result = db.execute("""UPDATE acquisitions
                SET status=?,package=COALESCE(?,package)
                WHERE case_number=? AND number=?""", (status,package,case,number))
            if not result.rowcount:
                raise ValueError("Acquisition not found")
            db.execute("INSERT INTO events VALUES (?,?,?,?)", (case,number,utc(),status))

    def rows(self, case):
        with self.connect() as db:
            return db.execute("SELECT number,url,status,package FROM acquisitions WHERE case_number=? ORDER BY number", (case,)).fetchall()
