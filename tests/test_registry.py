import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from app.database import Registry
from app.package import safe_name, build
from zipfile import ZipFile

class Tests(unittest.TestCase):
    def test_ids_not_reused(self):
        with TemporaryDirectory() as tmp:
            db=Registry(Path(tmp)/"test.db")
            db.add_case("001","Example")
            self.assertEqual(db.reserve("001","https://example.org","Site","All"),1)
            db.status("001",1,"Cancelled")
            self.assertEqual(db.reserve("001","https://example.org","Site","All"),2)

    def test_invalid_names(self):
        for name in ("CON","../escape","bad:folder"):
            with self.assertRaises(ValueError): safe_name(name)

    def test_package(self):
        with TemporaryDirectory() as tmp:
            path=build(tmp,"001","Example",1,"https://example.org","Site","All","2026-01-01","Example","1")
            with ZipFile(path) as z:
                self.assertIn("01_Hunchly/",z.namelist())
                self.assertEqual(len(z.namelist()),11)
            with self.assertRaises(FileExistsError):
                build(tmp,"001","Example",1,"https://example.org","Site","All","2026-01-01","Example","1")
