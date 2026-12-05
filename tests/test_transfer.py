import unittest
from pathlib import Path
from app.transfer import normalize_hash, hash_command, reference_email

class TransferTests(unittest.TestCase):
    def test_hash_format(self):
        self.assertEqual(normalize_hash(" a"*0 + "a"*64 + "\n"), "A"*64)
        for value in ("", "a"*63, "g"*64, "a"*65):
            with self.assertRaises(ValueError):
                normalize_hash(value)

    def test_literal_command(self):
        command = hash_command(Path("O'Brien.zip"))
        self.assertIn("O''Brien.zip", command)
        self.assertIn("-LiteralPath", command)
        self.assertTrue(command.endswith(").Hash"))

    def test_email(self):
        result = reference_email("001","Example",2,"https://example.org","Investigator",
                                 Path("package.zip"),"1.1","a"*64)
        self.assertIn("Intended case folder: 001 - Example", result)
        self.assertIn("SHA-256: " + "A"*64, result)
        self.assertIn("Preparation Package: package.zip", result)
        self.assertIn("SOP Version: 1.1", result)
