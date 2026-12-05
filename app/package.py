"""Create administrative ZIPs with the externally maintained Excel template."""
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile, ZIP_DEFLATED
import re
import subprocess
from shutil import copy2
from openpyxl import load_workbook
from app.sop import highest_released_sop

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "Acquisition_Session_Record.xlsx"
FOLDERS = ("00_Preparation", "01_Hunchly", "02_Screen_Recording",
           "03_Network_Capture", "04_HTTP_Archive", "05_Native_Files",
           "06_Acquisition_Logs", "07_Integrity_Verification")
VERSION = "2.1.0"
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

def git_info():
    try:
        def run(*args):
            return subprocess.check_output(["git", *args], cwd=ROOT,
                text=True, stderr=subprocess.DEVNULL, timeout=10).strip()
        return run("rev-parse", "HEAD"), run("status", "--porcelain", "--untracked-files=all") or "Clean"
    except (OSError, subprocess.SubprocessError):
        return "Unavailable", "Unavailable"

def populate_workbook(template, destination, fields):
    """Only fill designated cells; never recreate workbook layout."""
    book = load_workbook(template)
    try:
        ws = book["Session Information"]
        for row, field in enumerate(FIELDS, start=2):
            if ws.cell(row,1).value != field:
                raise ValueError(f"Template field mismatch at A{row}: expected {field}")
            cell = ws.cell(row,2)
            if cell.value not in (None, ""):
                raise ValueError(f"Template input cell B{row} must be empty")
            cell.value = str(fields[field])
            cell.data_type = "s"
        if any(word in str(cell.value).lower()
               for sheet in book for row in sheet for cell in row
               if cell.value is not None for word in ("description","scope","planned date")):
            raise ValueError("Template contains an obsolete field")
        book.save(destination)
    finally:
        book.close()

def build(output, case, name, number, url, investigator, *,
          sop_dir=None, template=TEMPLATE, prepared_at=None):
    """Build a new preparation ZIP, without touching existing evidence files."""
    if not investigator.strip():
        raise ValueError("Configure investigator in gitignored config.json")
    hostname = validate_url(url)
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Keep operational output outside the public repository")
    version, sop = highest_released_sop() if sop_dir is None else highest_released_sop(sop_dir)
    if not Path(template).is_file():
        raise FileNotFoundError(f"Standalone Excel template missing: {template}")
    now = prepared_at or datetime.now(timezone.utc)
    day = now.astimezone().strftime("%Y.%m.%d")
    session = safe_name(f"{number:03d} - {hostname} - {day}")
    case_folder = output / safe_name(case + " - " + name)
    target = case_folder / (session + ".zip")
    if target.exists():
        raise FileExistsError(target)
    commit, working_tree = git_info()
    fields = {"Case Number":case, "Case Name":name,
              "Acquisition ID":f"{number:03d}", "Target URL":url,
              "Investigator":investigator.strip(), "SOP Version":version,
              "Preparation UTC":now.astimezone(timezone.utc).isoformat(),
              "Utility Version":VERSION, "Git Commit":commit,
              "Git Working Tree Status":working_tree,
              "Repository":"https://github.com/heliona203/digital-preservation-utilities",
              "Preparation ZIP":target.name}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for folder in FOLDERS:
            (root / folder).mkdir()
        populate_workbook(template, root / "06_Acquisition_Logs" / "Acquisition_Session_Record.xlsx", fields)
        prep = root / "00_Preparation"
        copy2(sop, prep / sop.name)
        (prep / "Collection_Instructions.txt").write_text(
            "\n".join(f"{k}: {v}" for k,v in fields.items()) + "\n", encoding="utf-8")
        inventory = list(FOLDERS) + [
            "00_Preparation/Collection_Instructions.txt",
            "00_Preparation/Package_Contents.txt", "00_Preparation/" + sop.name,
            "06_Acquisition_Logs/Acquisition_Session_Record.xlsx"]
        (prep / "Package_Contents.txt").write_text("\n".join(inventory)+"\n",encoding="utf-8")
        case_folder.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            try:
                with ZipFile(stream,"w",ZIP_DEFLATED) as archive:
                    for folder in FOLDERS:
                        archive.write(root / folder, folder + "/")
                    for file in sorted(root.rglob("*")):
                        if file.is_file():
                            archive.write(file,file.relative_to(root).as_posix())
            except Exception:
                target.unlink(missing_ok=True)
                raise
    return target
