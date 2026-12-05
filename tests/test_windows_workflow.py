"""Dummy-data Windows integration checks: native PowerShell only, no real collection."""
import csv
import hashlib
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from app.transfer import render_command

ROOT = Path(__file__).resolve().parents[1]
SUBJECT = "001 - Example"
FOLDERS = (
    "00_Preparation", "01_Hunchly", "02_Screen_Recording",
    "04_HTTP_Archive", "05_Native_Files",
    "06_Acquisition_Logs", "07_Integrity_Verification",
)


def prepare_dummy_zip(path, package_number, acquisition_number):
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        archive.writestr(SUBJECT + "/", "")
        archive.writestr(
            f"{SUBJECT}/00_Shared/Preparation/PKG-{package_number:03d}/Package_Information.txt",
            f"Dummy package {package_number}"
        )
        prefix = f"{SUBJECT}/ACQ-{acquisition_number:03d} - example.org/"
        for folder in FOLDERS:
            archive.writestr(prefix + folder + "/", "")
        archive.writestr(prefix + "00_Preparation/SOP_v1.4.md", "dummy test SOP")
        archive.writestr(prefix + "06_Acquisition_Logs/Acquisition_Session_Record.xlsx", "dummy workbook")
        archive.writestr(prefix + "01_Hunchly/capture.txt", f"evidence for {acquisition_number}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


class WindowsWorkflowTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Requires Windows PowerShell")
    def test_safe_merge_manifest_and_shared_reference_verification(self):
        shell = shutil.which("powershell.exe")
        if not shell:
            self.skipTest("Windows PowerShell 5.1 not installed")
        with TemporaryDirectory() as temporary:
            home = Path(temporary) / "FakeProfile"
            downloads = home / "Downloads"
            downloads.mkdir(parents=True)
            # Keep the runner's real USERPROFILE/PSModulePath: Windows PowerShell
            # discovers native modules (including Get-FileHash) via its actual profile.
            environment = dict(os.environ)
            zip_path = downloads / (SUBJECT + ".zip")
            case_root = downloads / SUBJECT
            script = Path(temporary) / "command.ps1"

            def run_ps(source, reader=None):
                source = source.replace(
                    "Join-Path $env:USERPROFILE 'Downloads'",
                    "Join-Path '" + str(home).replace("'", "''") + "' 'Downloads'"
                )
                # Get-FileHash is available on regular Windows PowerShell but can be
                # absent on a restricted CI module path. Test the workflow's logic
                # through the same .NET SHA256 implementation as a local shim.
                source = (
                    "function Get-FileHash { param([string]$LiteralPath, [string]$Algorithm) " +
                    "$sha=[System.Security.Cryptography.SHA256]::Create(); " +
                    "try{$fs=[IO.File]::OpenRead($LiteralPath); " +
                    "try{$h=$sha.ComputeHash($fs)}finally{$fs.Dispose()}; " +
                    "[pscustomobject]@{Hash=([BitConverter]::ToString($h)-replace '-','')}} " +
                    "finally{$sha.Dispose()} };\\n"
                ) + source
                script.write_text(source, encoding="utf-8")
                if reader is None:
                    args = [shell, "-NoProfile", "-NonInteractive", "-File", str(script)]
                else:
                    literal = str(script).replace("'", "''")
                    # Input is supplied as a local mock; no user prompts or online activity.
                    args = [shell, "-NoProfile", "-Command",
                            "function Read-Host {param([string]$Prompt) " +
                            reader +
                            "}; & '" + literal + "'"]
                return subprocess.run(args, capture_output=True, text=True,
                                      errors="replace", env=environment, timeout=60)

            extractor = (ROOT / "command_templates" / "02_extract_zip.txt").read_text(encoding="utf-8")

            first_hash = prepare_dummy_zip(zip_path, 1, 1)
            first = run_ps(render_command(extractor, "02_extract_zip.txt",
                                          SUBJECT, zip_path.name, first_hash))
            self.assertEqual(first.returncode, 0, first.stdout + "\n" + first.stderr)
            first_evidence = case_root / "ACQ-001 - example.org" / "01_Hunchly" / "capture.txt"
            self.assertEqual(first_evidence.read_text(), "evidence for 1")

            # Reuse the ZIP leafname without overwriting the earlier original package.
            archive_dir = Path(temporary) / "Verified_ZIP_Archive" / "PKG-001"
            archive_dir.mkdir(parents=True)
            shutil.move(str(zip_path), str(archive_dir / zip_path.name))
            second_hash = prepare_dummy_zip(zip_path, 2, 2)
            second_script = render_command(extractor, "02_extract_zip.txt",
                                           SUBJECT, zip_path.name, second_hash)
            second = run_ps(second_script)
            self.assertEqual(second.returncode, 0, second.stdout + "\n" + second.stderr)
            self.assertEqual(first_evidence.read_text(), "evidence for 1")
            self.assertTrue((case_root / "ACQ-002 - example.org" / "01_Hunchly" / "capture.txt").is_file())

            # Reapplying the same batch must fail without altering earlier evidence.
            collision = run_ps(second_script)
            self.assertNotEqual(collision.returncode, 0,
                                "A repeated package unexpectedly overwrote existing paths")
            self.assertEqual(first_evidence.read_text(), "evidence for 1")

            shared = case_root / "00_Shared" / "SESSION-001"
            shared.mkdir(parents=True)
            for name in ("Environment.txt", "Clock_Sync_Start.txt", "Clock_Sync_End.txt"):
                (shared / name).write_text("dummy " + name, encoding="utf-8")

            manifest_template = (ROOT / "command_templates" / "04_manifest.txt").read_text(encoding="utf-8")
            manifest_command = render_command(manifest_template, "04_manifest.txt",
                                              SUBJECT, zip_path.name, second_hash)
            response = (
                "if($Prompt -like 'Acquisition number*'){return '001'} "
                "if($Prompt -like 'Applicable SESSION IDs*'){return '001'} "
                "throw ('Unexpected input request: '+$Prompt)"
            )
            sealed = run_ps(manifest_command, reader=response)
            self.assertEqual(sealed.returncode, 0, sealed.stdout + "\n" + sealed.stderr)
            acquisition = case_root / "ACQ-001 - example.org"
            manifest = acquisition / "07_Integrity_Verification" / "SHA256_Manifest.csv"
            refs = acquisition / "06_Acquisition_Logs" / "Session_References.csv"
            self.assertTrue(manifest.is_file())
            self.assertTrue(refs.is_file())
            with refs.open(encoding="utf-8-sig", newline="") as handle:
                entries = list(csv.DictReader(handle))
            self.assertEqual(len(entries), 3)
            self.assertEqual({row["RelativePath"].split("/")[-1] for row in entries},
                             {"Environment.txt", "Clock_Sync_Start.txt", "Clock_Sync_End.txt"})
            reference_hash = hashlib.sha256(manifest.read_bytes()).hexdigest()

            # Copy both acquisition and shared records, retaining the case hierarchy.
            transferred = Path(temporary) / "Transferred"
            destination_subject = transferred / SUBJECT
            shutil.copytree(case_root, destination_subject)
            destination_acq = destination_subject / "ACQ-001 - example.org"
            verify_template = (ROOT / "command_templates" / "05_verify_evidence.txt").read_text(encoding="utf-8")
            folder_literal = str(destination_acq).replace("'", "''")
            verify_reader = (
                "if($Prompt -like 'Destination acquisition directory*'){return '" + folder_literal + "'} "
                "if($Prompt -like 'Reference MANIFEST SHA-256*'){return '" + reference_hash + "'} "
                "throw ('Unexpected input request: '+$Prompt)"
            )
            verified = run_ps(verify_template, reader=verify_reader)
            self.assertEqual(verified.returncode, 0, verified.stdout + "\n" + verified.stderr)

            # The ACQ manifest is unchanged, but altered shared logs must be rejected.
            tampered = destination_subject / "00_Shared" / "SESSION-001" / "Environment.txt"
            tampered.write_text("deliberately altered", encoding="utf-8")
            rejected = run_ps(verify_template, reader=verify_reader)
            self.assertNotEqual(rejected.returncode, 0,
                                "Tampered shared environment log incorrectly passed verification")


if __name__ == "__main__":
    unittest.main()
