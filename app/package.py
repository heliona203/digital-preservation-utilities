"""Prepare one case-named ZIP containing a batch of numbered acquisitions."""
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import re
import subprocess
from shutil import copy2
from urllib.parse import urlsplit
from openpyxl import load_workbook
from app.sop import highest_released_sop

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "Acquisition_Session_Record_v2.xlsx"
FOLDERS = ("00_Preparation", "01_Hunchly", "02_Screen_Recording",
           "04_HTTP_Archive", "05_Native_Files",
           "06_Acquisition_Logs", "07_Integrity_Verification")
VERSION = "2.5.0"
FIELDS = ("Case Number", "Case Name", "Acquisition ID", "Target URL",
          "Investigator", "SOP Version", "Preparation UTC", "Utility Version",
          "Git Commit", "Git Working Tree Status", "Repository", "Preparation ZIP")

def safe_name(value):
    if not value or value != value.strip() or value.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]', value):
        raise ValueError("Invalid Windows folder name")
    if value in (".", "..") or PureWindowsPath(value).is_reserved():
        raise ValueError("Reserved Windows folder name")
    return value

def validate_url(url):
    try:
        parts = urlsplit(url)
        if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
            raise ValueError("Enter a valid HTTP(S) target URL")
        return parts.hostname.lower().encode("idna").decode("ascii")
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Enter a valid HTTP(S) target URL") from exc

def acquisition_folder(number, url):
    """Stable ID plus readable URL label; query/fragment stay in the workbook."""
    validate_url(url)
    parts = urlsplit(url)
    label = (parts.hostname or "") + (f":{parts.port}" if parts.port else "") + parts.path
    label = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", label).strip(" ._")
    # Bound UTF-16 units conservatively, including non-BMP characters.
    label = label.encode("utf-16-le")[:100].decode("utf-16-le", errors="ignore").rstrip(" .")
    return safe_name(f"ACQ-{number:03d} - {label or 'target'}")

def git_info():
    try:
        def run(*args):
            return subprocess.check_output(["git", *args], cwd=ROOT,
                text=True, stderr=subprocess.DEVNULL, timeout=10).strip()
        return run("rev-parse", "HEAD"), run("status", "--porcelain", "--untracked-files=all") or "Clean"
    except (OSError, subprocess.SubprocessError):
        return "Unavailable", "Unavailable"

def populate_workbook(template, destination, fields):
    """Only populate the designated cells in the maintained workbook."""
    book = load_workbook(template)
    try:
        ws = book["Session Information"]
        for row, field in enumerate(FIELDS, start=2):
            if ws.cell(row, 1).value != field:
                raise ValueError(f"Template field mismatch at A{row}: expected {field}")
            cell = ws.cell(row, 2)
            if cell.value not in (None, ""):
                raise ValueError(f"Template input cell B{row} must be empty")
            cell.value = str(fields[field])
            cell.data_type = "s"
        if "Technical Environment" in book.sheetnames or "Notes and Custody" in book.sheetnames:
            raise ValueError("The v2 workbook template was not updated")
        if book["Procedural Checklist"]["A2"].value != "Record start clock status and inspect results":
            raise ValueError("Checklist must begin with the session clock procedure")
        book.save(destination)
    finally:
        book.close()

def build_batch(output, case, name, acquisitions, investigator, package_id, *,
                sop_dir=None, template=TEMPLATE, prepared_at=None):
    """Build a non-overwriting ZIP. acquisitions is [(number, URL), ...]."""
    if not investigator.strip():
        raise ValueError("Configure investigator in gitignored config.json")
    if not acquisitions:
        raise ValueError("Select at least one target URL")
    if len({n for n, _ in acquisitions}) != len(acquisitions):
        raise ValueError("Duplicate acquisition IDs")
    for number, url in acquisitions:
        if number <= 0:
            raise ValueError("Acquisition ID must be positive")
        validate_url(url)
    subject = safe_name(case + " - " + name)
    if not re.fullmatch(r"PKG-\d{3,}", package_id):
        raise ValueError("Invalid package ID")
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Keep operational output outside the public repository")
    version, sop = highest_released_sop() if sop_dir is None else highest_released_sop(sop_dir)
    if not Path(template).is_file():
        raise FileNotFoundError(f"Standalone Excel template missing: {template}")
    now = prepared_at or datetime.now(timezone.utc)
    # Identical ZIP leafnames are isolated by package ID on the administrative PC.
    directory = output / subject / package_id
    target = directory / (subject + ".zip")
    if target.exists():
        raise FileExistsError(target)
    commit, working_tree = git_info()
    common = {
        "Case Number": case, "Case Name": name,
        "Investigator": investigator.strip(), "SOP Version": version,
        "Preparation UTC": now.astimezone(timezone.utc).isoformat(),
        "Utility Version": VERSION, "Git Commit": commit,
        "Git Working Tree Status": working_tree,
        "Repository": "https://github.com/heliona203/digital-preservation-utilities",
        "Preparation ZIP": target.name,
    }
    with TemporaryDirectory() as temp:
        root = Path(temp) / subject
        prep = root / "00_Shared" / "Preparation" / package_id
        prep.mkdir(parents=True)
        (prep / "Package_Information.txt").write_text(
            "\n".join([f"Package ID: {package_id}",
                       f"Case Number: {case}", f"Case Name: {name}",
                       f"Preparation UTC: {common['Preparation UTC']}",
                       f"Acquisitions: {', '.join(f'ACQ-{n:03d}' for n, _ in acquisitions)}",
                       *[f"{acquisition_folder(n, url)}: {url}" for n, url in acquisitions]]) + "\n",
            encoding="utf-8")
        for number, url in acquisitions:
            acq = root / acquisition_folder(number, url)
            for folder in FOLDERS:
                (acq / folder).mkdir(parents=True, exist_ok=True)
            fields = dict(common, **{"Acquisition ID": f"{number:03d}", "Target URL": url})
            populate_workbook(template, acq / "06_Acquisition_Logs" / "Acquisition_Session_Record.xlsx", fields)
            local_prep = acq / "00_Preparation"
            copy2(sop, local_prep / sop.name)
            (local_prep / "Collection_Instructions.txt").write_text(
                f"Package ID: {package_id}\n" +
                "\n".join(f"{key}: {value}" for key, value in fields.items()) + "\n",
                encoding="utf-8")
        (prep / "Package_Contents.txt").write_text(
            "\n".join(sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))) + "\n",
            encoding="utf-8")
        directory.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            try:
                with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
                    archive.write(root, subject + "/")
                    for item in sorted(root.rglob("*")):
                        rel = item.relative_to(root).as_posix()
                        archive.write(item, subject + "/" + rel + ("/" if item.is_dir() else ""))
            except Exception:
                target.unlink(missing_ok=True)
                raise
    return target

def build(output, case, name, number, url, investigator, **kwargs):
    """Compatibility wrapper for one acquisition; prefer build_batch."""
    return build_batch(output, case, name, [(number, url)], investigator,
                       f"PKG-{number:03d}", **kwargs)
