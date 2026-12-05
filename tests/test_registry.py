import io
import sqlite3
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from openpyxl import load_workbook
from app.database import Registry
from app.package import build, safe_name, FIELDS
from app.sop import highest_released_sop
from app.config import load_config

class Tests(unittest.TestCase):
    def test_ids_not_reused(self):
        with TemporaryDirectory() as tmp:
            db=Registry(Path(tmp)/"test.db")
            db.add_case("001","Example")
            self.assertEqual(db.reserve("001","https://example.org"),1)
            db.status("001",1,"Cancelled")
            self.assertEqual(db.reserve("001","https://example.org"),2)

    def test_migration_preserves_history_and_backs_up(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"legacy.db"
            with sqlite3.connect(path) as db:
                db.executescript("""CREATE TABLE cases(number TEXT PRIMARY KEY,name TEXT);
                    INSERT INTO cases VALUES ('001','Example');
                    CREATE TABLE acquisitions(case_number TEXT,number INTEGER,url TEXT,description TEXT,scope TEXT,prepared TEXT,status TEXT,package TEXT,PRIMARY KEY(case_number,number));
                    INSERT INTO acquisitions VALUES ('001',7,'https://example.org','Old description','Old scope','2026-01-01','Collected','old.zip');
                    CREATE TABLE events(case_number TEXT,number INTEGER,time TEXT,detail TEXT);
                    INSERT INTO events VALUES('001',7,'2026-01-02','Collected');""")
            registry=Registry(path)
            self.assertEqual(registry.rows("001"),[(7,"https://example.org","Collected","old.zip")])
            self.assertEqual(registry.reserve("001","https://new.example.org"),8)
            self.assertTrue(list(Path(tmp).glob("*.bak")))
            with sqlite3.connect(path) as db:
                columns=[r[1] for r in db.execute("PRAGMA table_info(acquisitions)")]
                self.assertNotIn("description",columns)
                self.assertNotIn("scope",columns)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0],1)
            Registry(path)

    def test_invalid_names(self):
        for name in ("CON","../escape","bad:folder"):
            with self.assertRaises(ValueError): safe_name(name)

    def test_sop_numeric_order_and_draft_exclusion(self):
        with TemporaryDirectory() as tmp:
            for filename in ("SOP_v1.9.md","SOP_v1.10.md","SOP_v2.0_draft.md"):
                (Path(tmp)/filename).write_text("Test")
            self.assertEqual(highest_released_sop(tmp)[0],"1.10")

    def test_missing_sop(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError): highest_released_sop(tmp)

    def test_package_and_excel_have_no_obsolete_fields(self):
        with TemporaryDirectory() as tmp:
            instant=datetime(2026,12,4,tzinfo=timezone.utc)
            path=build(tmp,"001","Example",1,"https://example.org/path","Example Investigator",prepared_at=instant)
            self.assertEqual(path.parent, Path(tmp).resolve())
            self.assertTrue(path.name.startswith('001 - 001 - example.org - '))
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            with ZipFile(path) as archive:
                self.assertIn("01_Hunchly/",archive.namelist())
                self.assertNotIn("03_Network_Capture/",archive.namelist())
                self.assertEqual(len([p for p in archive.namelist() if p.startswith("00_Preparation/SOP_v")]),1)
                workbook=load_workbook(io.BytesIO(archive.read("06_Acquisition_Logs/Acquisition_Session_Record.xlsx")))
                labels=[workbook["Session Information"].cell(i,1).value for i in range(2,2+len(FIELDS))]
                self.assertEqual(labels,list(FIELDS))
                values=" ".join(str(c.value) for ws in workbook for row in ws for c in row if c.value is not None)
                for forbidden in ("Target Description","Collection Scope","Planned date","Wireshark","Npcap","network capture"):
                    self.assertNotIn(forbidden,values)
                self.assertEqual(workbook["Session Information"]["B7"].value,"1.3")
                instructions=archive.read("00_Preparation/Collection_Instructions.txt").decode()
                for forbidden in ("Description","Scope","Planned date"):
                    self.assertNotIn(forbidden,instructions)
            with self.assertRaises(FileExistsError):
                build(tmp,"001","Example",1,"https://example.org/path","Example Investigator",prepared_at=instant)

    def test_local_config(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"config.json"
            self.assertEqual(load_config(path)["investigator"],"")
            path.write_text('{"investigator": "Example User"}')
            self.assertEqual(load_config(path)["investigator"],"Example User")

if __name__ == "__main__":
    unittest.main()
