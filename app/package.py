"""Build new administrative ZIPs, never read existing evidence directories."""
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import re
import subprocess
from app.workbook_builder import workbook
from app.database import utc

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("00_Preparation","01_Hunchly","02_Screen_Recording",
           "03_Network_Capture","04_HTTP_Archive","05_Native_Files",
           "06_Acquisition_Logs","07_Integrity_Verification")
VERSION = "2.0.0"

def safe_name(value):
    """Reject Windows-invalid components, including reserved device names."""
    if not value or value != value.strip() or value.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]',value):
        raise ValueError("Invalid Windows folder name")
    if value in (".","..") or PureWindowsPath(value).is_reserved():
        raise ValueError("Reserved Windows folder name")
    return value

def git_info():
    # Git is queried only on the administrative computer; no network access.
    try:
        def run(*args):
            return subprocess.check_output(["git",*args],cwd=ROOT,text=True,stderr=subprocess.DEVNULL,timeout=10).strip()
        return run("rev-parse","HEAD"), run("status","--porcelain","--untracked-files=all") or "Clean"
    except (OSError, subprocess.SubprocessError):
        return "Unavailable","Unavailable"

def build(output, case, name, number, url, description, scope, date, investigator, sop):
    """Build in a fresh temporary directory; publish ZIP without overwriting."""
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Keep operational output outside the public repository.")
    case_folder = output / safe_name(case + " - " + name)
    session = safe_name(f"{number:03d} - {description} - {date}")
    case_folder.mkdir(parents=True,exist_ok=True)
    target = case_folder / (session + ".zip")
    commit,status = git_info()
    fields = {"Case Number":case,"Case Name":name,"Acquisition ID":f"{number:03d}",
              "Target URL":url,"Target Description":description,"Collection Scope":scope,
              "Planned date":date,"Investigator":investigator,"SOP Version":sop,
              "Preparation UTC":utc(),"Utility Version":VERSION,"Git Commit":commit,
              "Git Working Tree Status":status,"Repository":"https://github.com/heliona203/digital-preservation-utilities",
              "Preparation ZIP":target.name}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for folder in FOLDERS:
            (root/folder).mkdir()
        workbook(root/"06_Acquisition_Logs/Acquisition_Session_Record.xlsx",fields)
        prep = root/"00_Preparation"
        (prep/"Collection_Instructions.txt").write_text("\n".join(f"{k}: {v}" for k,v in fields.items()),encoding="utf-8")
        (prep/"Package_Contents.txt").write_text("\n".join(FOLDERS)+"\n00_Preparation/Collection_Instructions.txt\n00_Preparation/Package_Contents.txt\n06_Acquisition_Logs/Acquisition_Session_Record.xlsx\n",encoding="utf-8")
        # Explicit directory entries preserve empty folders. No external files
        # are copied into the staging area.
        with target.open("xb") as stream:
            with ZipFile(stream,"w",ZIP_DEFLATED) as archive:
                for folder in FOLDERS:
                    archive.write(root/folder,folder+"/")
                for file in sorted(root.rglob("*")):
                    if file.is_file():
                        archive.write(file,file.relative_to(root).as_posix())
    return target
