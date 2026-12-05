import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app.transfer import normalize_hash, hash_command, reference_email, command_sections, render_command, COMMANDS, package_sop, package_commit

class TransferTests(unittest.TestCase):
    def test_package_metadata_without_sop_file(self):
        from zipfile import ZipFile
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("001 - Example/00_Shared/PKG-001/Package_Information.txt",
                                 "SOP Version: 1.5\nGit Commit: abc123\n")
            self.assertEqual(package_sop(path), "1.5")
            self.assertEqual(package_commit(path), "abc123")

    def test_hash_format(self):
        self.assertEqual(normalize_hash("a"*64+"\n"),"A"*64)
        for value in ("","a"*63,"g"*64,"a"*65):
            with self.assertRaises(ValueError): normalize_hash(value)

    def test_literal_command(self):
        command=hash_command(Path("O'Brien.zip"))
        self.assertIn("O''Brien.zip",command)
        self.assertIn("-LiteralPath",command)

    def test_new_email_and_all_commands(self):
        email=reference_email("001","Example","PKG-002",
            [(4,"https://example.org"),(5,"https://social.example")],
            "Investigator",Path("001 - Example.zip"),"1.4","a"*64)
        self.assertIn("Preparation Package ID: PKG-002",email)
        self.assertIn("ACQ-004",email)
        self.assertIn("ACQ-005",email)
        self.assertIn("Preparation ZIP SHA-256: "+"A"*64,email)
        self.assertIn("Downloads\\001 - Example.zip",email)
        self.assertIn("Downloads\\001 - Example",email)
        self.assertNotIn("Defender",email)
        self.assertNotIn("Briefly visually",email)
        self.assertNotIn("Close Outlook",email)
        self.assertIn("00_Shared/SESSION",email)
        for heading,filename,_guidance in COMMANDS:
            self.assertIn(heading,email)
            self.assertIn(filename,email)
            content=(Path(__file__).resolve().parents[1]/"command_templates"/filename).read_text(encoding="utf-8")
            self.assertIn(render_command(content,filename,"001 - Example","001 - Example.zip","a"*64),email)

    def test_compact_subject(self):
        for entries, suffix in (
            ([(1, "https://example.org")], "ACQ-001"),
            ([(1, "https://example.org"), (26, "https://example.net")], "ACQ-001 … ACQ-026"),
            ([(26, "https://example.net"), (1, "https://example.org")], "ACQ-001 … ACQ-026"),
        ):
            email = reference_email("192", "Example", "PKG-002", entries,
                                    "Investigator", Path("192 - Example.zip"), "1.4", "a"*64)
            self.assertEqual(email.splitlines()[0],
                             "Subject: Digital Preservation | Case 192 | " + suffix)
            self.assertIn("Preparation Package ID: PKG-002", email)
            self.assertIn("Acquisition IDs: " + ", ".join(f"ACQ-{n:03d}" for n, _ in entries), email)

    def test_defaults_and_prepared_hash(self):
        zipScript=Path("command_templates/01_verify_zip.txt").read_text(encoding="utf-8")
        rendered=render_command(zipScript,"01_verify_zip.txt","001 - O'Brien",
                                "001 - O'Brien.zip","a"*64)
        self.assertIn("Join-Path (Join-Path $env:USERPROFILE 'Downloads') '001 - O''Brien.zip'",rendered)
        self.assertIn("$expected = '"+"A"*64+"'",rendered)
        self.assertIn("Not found: $defaultPath",rendered)
        clock=Path("command_templates/03_clock.txt").read_text(encoding="utf-8")
        self.assertIn("Hunchly Desktop",clock)
        self.assertIn("SESSION-",clock)
        self.assertIn("Clock_Sync_End.txt",clock)
        self.assertIn("Environment.txt",clock)
        self.assertIn("'s','start'",clock)
        self.assertIn("'e','end'",clock)
        self.assertNotIn("Excel.Application",clock)
        manifest=Path("command_templates/04_manifest.txt").read_text(encoding="utf-8")
        self.assertIn("Session_References.csv",manifest)
        destination=Path("command_templates/05_verify_evidence.txt").read_text(encoding="utf-8")
        self.assertIn("Session_References.csv",destination)

    def test_windows_powershell_parses_raw_and_rendered_commands(self):
        """Only parse; NEVER execute workstation commands in CI."""
        import shutil
        import subprocess
        shell=shutil.which("powershell.exe")
        if not shell:
            self.skipTest("Windows PowerShell 5.1 not installed")
        with TemporaryDirectory() as tmp:
            script_path=Path(tmp)/"check.ps1"
            for heading,filename,_ in COMMANDS:
                original=Path("command_templates",filename).read_text(encoding="utf-8")
                rendered=render_command(original,filename,"001 - O'Brien",
                                        "001 - O'Brien.zip","a"*64)
                for label,source in (("raw",original),("rendered",rendered)):
                    script_path.write_text(source,encoding="utf-8")
                    literal=str(script_path).replace("'","''")
                    validation=(
                        "$tokens=$null;$parseErrors=$null;"
                        f"[System.Management.Automation.Language.Parser]::ParseFile('{literal}',"
                        "[ref]$tokens,[ref]$parseErrors)|Out-Null;"
                        "if($parseErrors.Count -gt 0){"
                        "$parseErrors|ForEach-Object {Write-Host $_.Message};exit 1}"
                    )
                    result=subprocess.run([shell,"-NoProfile","-NonInteractive","-Command",validation],
                                          capture_output=True,text=True,timeout=30)
                    self.assertEqual(result.returncode,0,
                                     f"{heading} ({label}): {result.stdout} {result.stderr}")

    def test_missing_template_fails_closed(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError): command_sections(tmp)

    def test_safe_extract_collision_guard(self):
        content=Path("command_templates/02_extract_zip.txt").read_text(encoding="utf-8")
        for token in ("ExtractToDirectory","ZIP_Extraction_","Refusing overwrite",
                      "Existing file/path collision","Move-Item","SHA256"):
            self.assertIn(token,content)

if __name__=="__main__":
    unittest.main()
