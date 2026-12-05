"""Format complete manual Outlook transfer instructions. Never execute commands."""
import re
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = (
    ("1. Independently verify the ZIP before extraction", "01_verify_zip.txt",
     "Run on preservation laptop; enter downloaded ZIP path and SHA-256 from this email. Stop if verification fails."),
    ("2. Record workstation and software versions", "06_environment.txt",
     "Run after extraction; enter the extracted acquisition directory. Review NOT DETECTED entries."),
    ("3. Record clock status at start and end", "03_clock.txt",
     "Run with Start before collection and End afterward. Review offsets and any errors."),
    ("4. Record actual acquisition start and end times", "07_acquisition_time.txt",
     "Run at the actual start and end of acquisition, selecting the matching phase."),
    ("5. Finalize SHA-256 manifest", "04_manifest.txt",
     "Close the workbook and evidence files first. Email the MANIFEST hash separately."),
    ("6. Verify transferred evidence at destination", "05_verify_evidence.txt",
     "Use the MANIFEST reference hash from the separate Outlook email, not the ZIP hash."),
)


def normalize_hash(value):
    value = value.strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError("Paste exactly 64 hexadecimal characters from PowerShell.")
    return value.upper()


def hash_command(path):
    quoted = str(Path(path).resolve()).replace("'", "''")
    return f"(Get-FileHash -Algorithm SHA256 -LiteralPath '{quoted}' -ErrorAction Stop).Hash"


def package_sop(path):
    with ZipFile(path) as archive:
        names = [n for n in archive.namelist()
                 if re.fullmatch(r"00_Preparation/SOP_v\d+(?:\.\d+)*\.md", n)]
    if len(names) != 1:
        raise ValueError("Expected exactly one packaged SOP")
    return names[0].split("SOP_v", 1)[1][:-3]


def package_commit(path):
    """Read the preparation-time Git commit from the ZIP."""
    try:
        with ZipFile(path) as archive:
            data = archive.read("00_Preparation/Collection_Instructions.txt").decode("utf-8")
        for line in data.splitlines():
            if line.startswith("Git Commit: "):
                return line.partition(": ")[2]
    except (FileNotFoundError, KeyError, OSError):
        pass
    return "Unavailable"


def command_sections(template_dir=None):
    root = Path(template_dir) if template_dir is not None else ROOT / "command_templates"
    sections = []
    for heading, filename, guidance in COMMANDS:
        command = (root / filename).read_text(encoding="utf-8")
        if not command.strip():
            raise ValueError(f"Empty command template: {filename}")
        sections.extend((
            "", "=" * 72, f"{heading} [{filename}]", guidance, "",
            "BEGIN POWERSHELL COMMAND — copy only text between markers",
            command.rstrip(), "END POWERSHELL COMMAND"
        ))
    return "\n".join(sections)


def reference_email(case, name, number, url, investigator, package, sop, digest, template_dir=None):
    digest = normalize_hash(digest)
    lines = [
        f"Subject: Digital Preservation | Preparation Package | Case {case} | Acquisition {number:03d}",
        "",
        f"Case Number: {case}",
        f"Case Name: {name}",
        f"Intended case folder: {case} - {name}",
        f"Acquisition ID: {number:03d}",
        f"Target URL: {url}",
        f"Investigator: {investigator}",
        f"SOP Version: {sop}",
        f"Preparation Git Commit: {package_commit(package)}",
        "",
        f"Preparation Package: {Path(package).name}",
        f"Preparation ZIP SHA-256: {digest}",
        "",
        "The reference ZIP hash was independently calculated using native PowerShell.",
        "Independently verify the downloaded ZIP before extraction. Stop on mismatch.",
        "The intended case folder is an organizational label, not a hashed artifact.",
        "",
        "OPERATING PROCEDURE",
        "1. Download the original preparation ZIP from approved storage.",
        "2. Run emailed ZIP verification; retain its saved log.",
        "3. Scan with Defender; extract to a new acquisition directory.",
        "4. Briefly visually review extracted administrative files and empty evidence folders.",
        "5. Run environment and initial clock commands; review any exceptions.",
        "6. Close Outlook/pCloud before evidence collection and retain this email offline.",
        "7. Start approved collection tools; run acquisition Start log; collect; run End log.",
        "8. Save outputs, run final clock command; finalize and close Excel.",
        "9. Generate manifest, separately email its hash, transfer and verify destination.",
        "",
        "PowerShell instructions below are TEXT, not executed by the administrative utility.",
        "Paste deliberately into native Windows PowerShell on the appropriate workstation.",
        "Independently review these templates against the approved repository revision before client use.",
        "Logs are editable administrative records, not independent timestamp certificates.",
    ]
    return "\n".join(lines) + "\n" + command_sections(template_dir)
