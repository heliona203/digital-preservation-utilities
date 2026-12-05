"""Render full native PowerShell commands in a copyable Outlook reference."""
import re
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = (
    ("1. Independently verify downloaded ZIP", "01_verify_zip.txt",
     "Run on the preservation workstation. The ZIP path defaults to Downloads; stop if the hash fails."),
    ("2. Safely extract and merge new acquisitions", "02_extract_zip.txt",
     "Run ONLY after ZIP verification. Rechecks hash, stages extraction, refuses collisions, and never overwrites prior acquisitions."),
    ("3. Start or end a work session, including environment checks", "03_clock.txt",
     "Run S/Start at the beginning of each work session; E/End when finished. Each Start collects a new environment snapshot."),
    ("4. Seal one acquisition and bind shared session records", "04_manifest.txt",
     "Select the acquisition; enter every applicable SESSION ID; finalize workbook before manifest generation. Email manifest hash separately."),
    ("5. Verify destination evidence and referenced sessions", "05_verify_evidence.txt",
     "Run ONLY on the destination copy; select destination ACQ directory explicitly, with its shared session directory transferred alongside."),
)

def normalize_hash(value):
    value = value.strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError("Paste exactly 64 hexadecimal characters from PowerShell.")
    return value.upper()

def hash_command(path):
    quoted = str(Path(path).resolve()).replace("'", "''")
    return f"(Get-FileHash -Algorithm SHA256 -LiteralPath '{quoted}' -ErrorAction Stop).Hash"

def powershell_literal(value):
    return "'" + str(value).replace("'", "''") + "'"

def package_metadata(path):
    with ZipFile(path) as archive:
        names = [n for n in archive.namelist()
                 if re.fullmatch(r"[^/]+/00_Shared/PKG-\d+/Package_Information\.txt", n)]
        if len(names) != 1:
            raise ValueError("Expected exactly one package information file")
        data = archive.read(names[0]).decode("utf-8")
    fields = {}
    for line in data.splitlines():
        key, sep, value = line.partition(": ")
        if sep and key in ("SOP Version", "Git Commit"):
            if key in fields:
                raise ValueError(f"Duplicate package metadata: {key}")
            fields[key] = value
    return fields

def package_sop(path):
    version = package_metadata(path).get("SOP Version", "")
    if not re.fullmatch(r"\d+(?:\.\d+)*", version):
        raise ValueError("Missing or invalid SOP version in package information")
    return version

def package_commit(path):
    try:
        return package_metadata(path).get("Git Commit", "Unavailable")
    except FileNotFoundError:
        return "Unavailable"

def _replace_prompt(command, variable, replacement, filename):
    lines = command.splitlines()
    matches = [i for i, line in enumerate(lines)
               if line.strip().startswith("$" + variable + " = ") and "Read-Host" in line]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {variable} path prompt in {filename}")
    lines[matches[0]] = replacement
    return "\n".join(lines)

def _subject_path(case_folder):
    return ("  $defaultSubject = Join-Path (Join-Path $env:USERPROFILE 'Downloads') " +
            powershell_literal(case_folder) + "\n" +
            "  if (!(Test-Path -LiteralPath $defaultSubject -PathType Container)) {\n" +
            '    Write-Host "Not found: $defaultSubject"\n' +
            "    $defaultSubject = (Read-Host 'Subject folder full path').Trim().Trim([char]34)\n" +
            "  }\n" +
            "  if (!(Test-Path -LiteralPath $defaultSubject -PathType Container)) { throw 'Subject folder missing' }\n")

def render_command(command, filename, case_folder, package_name, digest):
    if filename in ("01_verify_zip.txt", "02_extract_zip.txt"):
        prefix = (
            "  $defaultPath = Join-Path (Join-Path $env:USERPROFILE 'Downloads') " +
            powershell_literal(package_name) + "\n" +
            "  if (!(Test-Path -LiteralPath $defaultPath -PathType Leaf)) {\n" +
            '    Write-Host "Not found: $defaultPath"\n' +
            "    $defaultPath = (Read-Host 'Downloaded ZIP full path').Trim().Trim([char]34)\n" +
            "  }\n" +
            "  if (!(Test-Path -LiteralPath $defaultPath -PathType Leaf)) { throw 'ZIP not found' }\n" +
            "  $zip = (Get-Item -LiteralPath $defaultPath -ErrorAction Stop).FullName")
        command = _replace_prompt(command, "zip", prefix, filename)
        command = _replace_prompt(command, "expected",
                                  "  $expected = " + powershell_literal(normalize_hash(digest)), filename)
        if filename == "02_extract_zip.txt":
            command = _replace_prompt(command, "subjectName",
                                      "  $subjectName = " + powershell_literal(case_folder), filename)
    elif filename == "03_clock.txt":
        command = _replace_prompt(command, "subject",
                                  _subject_path(case_folder) +
                                  "  $subject = (Get-Item -LiteralPath $defaultSubject -ErrorAction Stop).FullName", filename)
    elif filename == "04_manifest.txt":
        prefix = (_subject_path(case_folder) +
                  "  $acqNumber = (Read-Host 'Acquisition number, for example 004').Trim()\n" +
                  "  if ($acqNumber -notmatch '^(?:ACQ-)?[0-9]{1,9}$') { throw 'Invalid acquisition number' }\n" +
                  "  $acqNumber = [int]($acqNumber -replace '^ACQ-', '')\n" +
                  "  if ($acqNumber -le 0) { throw 'Invalid acquisition number' }\n" +
                  "  $id = 'ACQ-{0:D3}' -f $acqNumber\n" +
                  "  $matches = @(Get-ChildItem -LiteralPath $defaultSubject -Directory -Force | Where-Object { $_.Name -eq $id -or $_.Name.StartsWith($id + ' - ', [StringComparison]::OrdinalIgnoreCase) })\n" +
                  "  if ($matches.Count -gt 1) { throw 'Ambiguous acquisition ID; investigate duplicate folders' }\n" +
                  "  $defaultPath = if ($matches.Count -eq 1) { $matches[0].FullName } else { Join-Path $defaultSubject $id }\n" +
                  "  if (!(Test-Path -LiteralPath $defaultPath -PathType Container)) {\n" +
                  '    Write-Host "Not found: $defaultPath"\n' +
                  "    $defaultPath = (Read-Host 'Acquisition folder full path').Trim().Trim([char]34)\n" +
                  "  }\n" +
                  "  $root = (Get-Item -LiteralPath $defaultPath -ErrorAction Stop).FullName")
        command = _replace_prompt(command, "root", prefix, filename)
    # Destination paths are NEVER inferred from Downloads: select transferred copy.
    return command

def command_sections(template_dir=None, *, case_folder=None, package_name=None, digest=None):
    root = Path(template_dir) if template_dir is not None else ROOT / "command_templates"
    sections = []
    for heading, filename, guidance in COMMANDS:
        command = (root / filename).read_text(encoding="utf-8")
        if not command.strip():
            raise ValueError(f"Empty command template: {filename}")
        if case_folder is not None:
            command = render_command(command, filename, case_folder, package_name, digest)
        sections.extend(("", "=" * 72, f"{heading} [{filename}]", guidance, "",
                         "BEGIN POWERSHELL COMMAND — copy only text between markers",
                         command.rstrip(), "END POWERSHELL COMMAND"))
    return "\n".join(sections)

def reference_email(case, name, package_id, acquisitions, investigator, package, sop, digest, template_dir=None):
    digest = normalize_hash(digest)
    if not acquisitions:
        raise ValueError("No acquisitions in reference email")
    subject = f"{case} - {name}"
    ids = ", ".join(f"ACQ-{n:03d}" for n,_ in acquisitions)
    numbers = sorted(n for n, _ in acquisitions)
    subject_ids = f"ACQ-{numbers[0]:03d}"
    if len(numbers) > 1:
        subject_ids += f" … ACQ-{numbers[-1]:03d}"
    lines = [
        f"Subject: Digital Preservation | Case {case} | {subject_ids}",
        "",
        f"Case Number: {case}",
        f"Case Name: {name}",
        f"Subject folder: {subject}",
        f"Preparation Package ID: {package_id}",
        f"Acquisition IDs: {ids}",
        *[f"ACQ-{n:03d} Target URL: {url}" for n,url in acquisitions],
        f"Investigator: {investigator}",
        f"SOP Version: {sop}",
        f"Preparation Git Commit: {package_commit(package)}",
        "",
        f"Preparation Package: {Path(package).name}",
        f"Preparation ZIP SHA-256: {digest}",
        "",
        "The ZIP hash above was independently calculated using native PowerShell.",
        "Do not extract or use the ZIP if independent verification fails.",
        "A package may add acquisitions to an existing subject folder; no existing files may be overwritten.",
        "",
        f"Expected ZIP: Downloads\\{Path(package).name}",
        f"Expected subject folder: Downloads\\{subject}",
        "Commands default to Downloads and prompt for missing paths.",
        "",
        "OPERATING PROCEDURE",
        "1. Save the original package ZIP in Downloads. If an older ZIP has the same name, archive the older verified ZIP under its package ID first. Do not overwrite it.",
        "2. Run the emailed ZIP verification PowerShell command; preserve its PASS/FAIL log.",
        "3. Run the emailed safe-extraction command; it stages files and stops on any existing-path collision.",
        "4. Start a work session using the combined S command. This records the start clock and a fresh technical environment report.",
        "5. Collect each target URL under its corresponding ACQ directory using approved tools.",
        "6. End the work session using E; use S again for any later work session.",
        "7. Manually enter applicable SESSION IDs and notes in each acquisition workbook.",
        "8. Close and save finalized workbooks and evidence outputs, then seal each acquisition with the manifest command.",
        "9. Separately email each manifest hash; transfer the relevant ACQ directory and referenced 00_Shared/SESSION directories to pCloud.",
        "",
        "These are full native PowerShell commands, not executed by the administrative utility.",
        "Review against the approved repository revision before preservation work.",
        "Logs are editable administrative records, not certified independent timestamps.",
    ]
    return "\n".join(lines) + "\n" + command_sections(
        template_dir, case_folder=subject, package_name=Path(package).name, digest=digest)
