"""Format complete manual Outlook transfer instructions. Never execute commands."""
import re
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = (
    ("1. Independently verify the ZIP before extraction", "01_verify_zip.txt",
     "Run on preservation laptop; expected ZIP path and reference SHA-256 are prefilled. Stop if verification fails."),
    ("2. Record workstation and software versions", "06_environment.txt",
     "Run after extraction; expected acquisition directory is prefilled. Review NOT DETECTED entries."),
    ("3. Record session boundaries and clock status", "03_clock.txt",
     "Run at the beginning and end of each preservation work session. Enter S/E or Start/End; review the automatically saved clock logs."),
    ("4. Finalize SHA-256 manifest", "04_manifest.txt",
     "Close the workbook and evidence files first. Email the MANIFEST hash separately."),
    ("5. Verify transferred evidence at destination", "05_verify_evidence.txt",
     "Run on the destination computer only; confirm the displayed path is the transferred copy. Use the MANIFEST reference hash from the separate Outlook email, not the ZIP hash."),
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



def powershell_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def render_command(command, filename, case_folder, package_name, digest):
    is_zip = filename == "01_verify_zip.txt"
    leaf = package_name if is_zip else Path(package_name).stem
    kind = "Leaf" if is_zip else "Container"
    variable = "zip" if is_zip else "root"
    prompt = "Downloaded ZIP full path" if is_zip else "Extracted acquisition directory"
    if filename == "05_verify_evidence.txt":
        prompt = "Destination acquisition directory"
    prefix = (
        "  $defaultPath = Join-Path (Join-Path (Join-Path $env:USERPROFILE 'Downloads') "
        + powershell_literal(case_folder) + ") " + powershell_literal(leaf) + "\n"
        + f"  if (!(Test-Path -LiteralPath $defaultPath -PathType {kind})) {{\n"
        + '    Write-Host "Not found: $defaultPath"\n'
        + f"    $defaultPath = (Read-Host '{prompt}').Trim().Trim('\"')\n"
        + "  }\n"
        + f"  if (!(Test-Path -LiteralPath $defaultPath -PathType {kind})) {{ throw 'Specified path not found' }}\n"
        + '  Write-Host "Using path: $defaultPath"\n'
        + ("  $zip = $defaultPath" if is_zip else "  $root = (Get-Item -LiteralPath $defaultPath -ErrorAction Stop).FullName")
    )
    lines = command.splitlines()
    matches = [i for i, line in enumerate(lines)
               if line.strip().startswith("$" + variable + " = ") and "Read-Host" in line]
    if len(matches) != 1:
        raise ValueError(f"Expected one path prompt in {filename}")
    lines[matches[0]] = prefix
    if is_zip:
        matches = [i for i, line in enumerate(lines)
                   if line.strip().startswith("$expected = ") and "Read-Host" in line]
        if len(matches) != 1:
            raise ValueError("Expected one ZIP reference hash prompt")
        lines[matches[0]] = "  $expected = " + powershell_literal(normalize_hash(digest))
    return "\n".join(lines)


def command_sections(template_dir=None, *, case_folder=None, package_name=None, digest=None):
    root = Path(template_dir) if template_dir is not None else ROOT / "command_templates"
    sections = []
    for heading, filename, guidance in COMMANDS:
        command = (root / filename).read_text(encoding="utf-8")
        if not command.strip():
            raise ValueError(f"Empty command template: {filename}")
        if case_folder is not None:
            command = render_command(command, filename, case_folder, package_name, digest)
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
        f"Expected ZIP: Downloads\\{case} - {name}\\{Path(package).name}",
        f"Expected extracted folder: Downloads\\{case} - {name}\\{Path(package).stem}",
        "Commands use these paths automatically; if missing, they prompt for the full path.",
        "",
        "OPERATING PROCEDURE",
        "1. Download the original preparation ZIP into the case folder under Downloads.",
        "2. Run emailed ZIP verification; retain its saved log.",
        "3. Scan with Defender; extract beside the ZIP into a folder with the ZIP basename (without .zip).",
        "4. Briefly visually review extracted administrative files and empty evidence folders.",
        "5. Run the environment command; review any exceptions.",
        "6. Run 03_clock.txt when beginning a preservation work session: enter S or Start.",
        "7. Close Outlook/pCloud before evidence collection; retain this email offline and collect with approved tools.",
        "8. Run 03_clock.txt when finishing that session: enter E or End. Repeat Start/End for later sessions.",
        "9. Manually transcribe session timestamps into the acquisition workbook; save and close Excel and evidence outputs.",
        "10. Generate manifest, separately email its hash, transfer and verify destination.",
        "",
        "PowerShell instructions below are TEXT, not executed by the administrative utility.",
        "Paste deliberately into native Windows PowerShell on the appropriate workstation.",
        "Independently review these templates against the approved repository revision before client use.",
        "Logs are editable administrative records, not independent timestamp certificates.",
    ]
    return "\n".join(lines) + "\n" + command_sections(template_dir, case_folder=f"{case} - {name}", package_name=Path(package).name, digest=digest)
