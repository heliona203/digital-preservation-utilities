import io
from contextlib import closing
import sqlite3
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from openpyxl import load_workbook
from app.database import Registry
from app.package import build, build_batch, safe_name, acquisition_folder, FIELDS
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
            with closing(sqlite3.connect(path)) as db:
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
            with closing(sqlite3.connect(path)) as db:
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

    def test_batch_zip_structure_and_maintained_workbooks(self):
        with TemporaryDirectory() as tmp:
            moment=datetime(2026,12,4,tzinfo=timezone.utc)
            path=build_batch(tmp,"001","Example",
                             [(1,"https://example.org/path"),(2,"https://www.example.com")],
                             "Example Investigator","PKG-001",prepared_at=moment)
            self.assertEqual(path.name,"001 - Example.zip")
            self.assertEqual(path.parent.name,"PKG-001")
            with ZipFile(path) as archive:
                prefix="001 - Example/"
                names=set(archive.namelist())
                self.assertIn(prefix+"00_Shared/PKG-001/Package_Information.txt",names)
                self.assertIn(prefix+"ACQ-001 - example.org_path/01_Hunchly/",names)
                self.assertIn(prefix+"ACQ-002 - www.example.com/01_Hunchly/",names)
                self.assertNotIn(prefix+"ACQ-003 - new.example.org/01_Hunchly/",names)
                self.assertNotIn(prefix+"ACQ-001 - example.org_path/03_Network_Capture/",names)
                for acq,url in ((1,"https://example.org/path"),(2,"https://www.example.com")):
                    base=prefix+acquisition_folder(acq,url)+"/"
                    wb=load_workbook(io.BytesIO(archive.read(
                        base+"06_Acquisition_Logs/Acquisition_Session_Record.xlsx")))
                    try:
                        self.assertEqual(wb.sheetnames,["Session Information","Procedural Checklist","Notes"])
                        info=wb["Session Information"]
                        self.assertEqual([info.cell(n,1).value for n in range(2,7)],list(FIELDS))
                        self.assertEqual(info["B5"].value,url)
                        self.assertIn("SOP Version: 1.5", archive.read(prefix+"00_Shared/PKG-001/Package_Information.txt").decode("utf-8"))
                        self.assertIn(prefix+"00_Shared/PKG-001/SOP_v1.5.md",names)
                        self.assertEqual(info["A10"].value,"Applicable SESSION IDs (comma-separated)")
                        self.assertIsNone(info["A16"].value)
                        self.assertIsNone(info["A17"].value)
                        notes=wb["Notes"]
                        self.assertEqual(notes["G1"].value,"SESSION ID")
                        self.assertEqual(notes["H1"].value,"Session notes")
                        self.assertIsNone(notes["I1"].value)
                        self.assertIsNone(notes["J1"].value)
                        self.assertEqual(wb["Procedural Checklist"]["A2"].value,
                                         "Record start clock status and inspect results")
                        self.assertEqual(wb["Notes"]["B1"].value,"Note")
                    finally: wb.close()
            with self.assertRaises(FileExistsError):
                build_batch(tmp,"001","Example",[(1,"https://example.org/path")],
                            "Example Investigator","PKG-001",prepared_at=moment)
            later=build_batch(tmp,"001","Example",[(3,"https://new.example.org")],
                              "Example Investigator","PKG-002",prepared_at=moment)
            self.assertEqual(path.name,later.name)
            self.assertNotEqual(path.parent,later.parent)
            with ZipFile(later) as archive:
                names=archive.namelist()
                self.assertFalse(any("/ACQ-001 - example.org_path/" in p for p in names))
                self.assertTrue(any("/ACQ-003 - new.example.org/" in p for p in names))
                self.assertFalse(any("/SESSION-001/" in p for p in names))

    def test_batch_ids_are_unique_and_not_reused(self):
        with TemporaryDirectory() as tmp:
            db=Registry(Path(tmp)/"registry.sqlite3")
            db.add_case("001","Example")
            package, entries=db.reserve_batch("001",["https://a.example","https://b.example"])
            self.assertEqual(package,"PKG-001")
            self.assertEqual([x[0] for x in entries],[1,2])
            db.package_status("001",package,"Preparation failed")
            db.status("001",2,"Preparation failed")
            package2, entries2=db.reserve_batch("001",["https://a.example"])
            self.assertEqual(package2,"PKG-002")
            self.assertEqual(entries2[0][0],3)
            with self.assertRaises(ValueError):
                db.reserve_batch("001",["https://same.example","https://same.example"])

    def test_local_config(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"config.json"
            self.assertEqual(load_config(path)["investigator"],"")
            path.write_text('{"investigator": "Example User"}')
            self.assertEqual(load_config(path)["investigator"],"Example User")

if __name__ == "__main__":
    unittest.main()

class AcquisitionFolderTests(unittest.TestCase):
    def test_windows_safe_label(self):
        self.assertEqual(acquisition_folder(1,"https://example.com/a/b?token=secret#fragment"),"ACQ-001 - example.com_a_b")
        self.assertEqual(acquisition_folder(2,"https://example.com:8080/a*"),"ACQ-002 - example.com_8080_a")
        self.assertLessEqual(len(acquisition_folder(3,"https://example.com/"+ "x"*500)),60)
