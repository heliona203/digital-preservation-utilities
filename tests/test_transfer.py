import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app.transfer import normalize_hash, hash_command, reference_email, command_sections, render_command, COMMANDS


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

    def test_email_embeds_full_command_text(self):
        email = reference_email("001", "Example", 2, "https://example.org",
                                "Investigator", Path("package.zip"), "1.2", "a"*64)
        self.assertIn("Intended case folder: 001 - Example", email)
        self.assertIn("Preparation ZIP SHA-256: " + "A"*64, email)
        self.assertIn("SOP Version: 1.2", email)
        self.assertIn("Briefly visually review", email)
        for heading, filename, guidance in COMMANDS:
            self.assertIn(filename, email)
            self.assertIn(heading, email)
            self.assertIn(guidance, email)
            content = (Path(__file__).resolve().parents[1] / "command_templates" / filename).read_text(encoding="utf-8")
            self.assertIn(render_command(content, filename, '001 - Example', 'package.zip', 'a'*64), email)
        self.assertNotIn("02_inspect_zip.txt", email)
        self.assertNotIn("07_acquisition_time.txt", email)
        self.assertIn("enter S or Start", email)
        self.assertIn("enter E or End", email)
        self.assertIn("Clock_Sync_", email)

    def test_missing_command_fails_closed(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                command_sections(tmp)

    def test_no_inventory_inspection_command(self):
        self.assertNotIn("02_inspect_zip.txt", [name for _, name, _ in COMMANDS])

    def test_single_clock_command_and_no_excel_automation(self):
        filenames = [name for _, name, _ in COMMANDS]
        self.assertEqual(filenames.count("03_clock.txt"), 1)
        self.assertNotIn("07_acquisition_time.txt", filenames)
        command = (Path(__file__).resolve().parents[1] / "command_templates" / "03_clock.txt").read_text(encoding="utf-8")
        for token in ("'s','start'", "'e','end'", "Clock_Sync_", "06_Acquisition_Logs", "time.nist.gov", "Out-File", "-NoClobber"):
            self.assertIn(token, command)
        self.assertNotIn("Excel.Application", command)
        self.assertNotIn("Acquisition_Start_", command)

    def test_email_defaults_and_escaping(self):
        email = reference_email("001", "O'Brien", 2, "https://example.org",
                                "Investigator", Path("package.zip"), "1.2", "a"*64)
        self.assertIn("'001 - O''Brien'", email)
        self.assertIn("'package.zip'", email)
        self.assertIn("'package'", email)
        self.assertIn("$expected = '" + "A"*64 + "'", email)
        self.assertIn('Not found: $defaultPath', email)
        self.assertIn("Read-Host 'Reference MANIFEST SHA-256 from Outlook'", email)
