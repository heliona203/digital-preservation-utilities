"""Build new administrative ZIPs, never read existing evidence directories."""
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import re
import subprocess
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Font, PatternFill
from app.database import utc

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("00_Preparation","01_Hunchly","02_Screen_Recording",
           "03_Network_Capture","04_HTTP_Archive","05_Native_Files",
           "06_Acquisition_Logs","07_Integrity_Verification")
VERSION = "2.0.0"
STEPS = [
    "Download ZIP; compare SHA-256 with Outlook reference",
    "Inspect archive inventory; scan with Defender; extract to new directory",
    "Confirm collection and integrity folders are empty",
    "Close Outlook and pCloud; record workstation and tool versions",
    "Record start clock status and inspect results",
    "Start OBS, Wireshark (no TLS secrets), Hunchly and DevTools",
    "Navigate to target; collect within scope",
    "Export Hunchly, sanitized HAR, native files and network capture",
    "Stop and save recording; record end clock status",
    "Review coverage, exceptions and finalized files",
    "Generate evidence manifest; calculate manifest SHA-256",
    "Send manifest hash to designated custodian via Outlook",
    "Manually transfer package to approved storage",
    "Verify destination hashes and completeness; record custody"
]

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

def literal(cell, value):
    # Force text even if user input begins with '='; never create formulas.
    cell.value = str(value)
    cell.data_type = "s"

def workbook(path, fields):
    """Create a simple workbook from scratch: no macros, links or formulas."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Session Information"
    ws.append(["Field","Value"])
    for key,value in fields.items():
        ws.append([key,None])
        literal(ws.cell(ws.max_row,2),value)
    for key in ("Reference ZIP SHA-256","Downloaded ZIP SHA-256","ZIP verification",
                "Workstation ID","Authentication status","Actual start UTC","Actual end UTC",
                "Actual coverage","Storage destination"):
        ws.append([key,""])
    checklist = wb.create_sheet("Procedural Checklist")
    checklist.append(["Procedure","Status","UTC","Notes"])
    for step in STEPS:
        checklist.append([step,"Pending","",""])
    dv = DataValidation(type="list",formula1='"Pending,Completed,Exception,Failed,N/A"')
    dv.error = "Choose a listed status"
    dv.showErrorMessage = True
    checklist.add_data_validation(dv)
    dv.add(f"B2:B{checklist.max_row}")
    env = wb.create_sheet("Technical Environment")
    env.append(["Item","Actual value"])
    for item in ("Hostname","Windows build","Time zone","Clock source","PowerShell","Chrome","Hunchly desktop","Hunchly extension","OBS","Wireshark","Npcap","Network configuration"):
        env.append([item,""])
    notes = wb.create_sheet("Notes and Custody")
    notes.append(["UTC","Event / exception","Person","Source / destination","Notes"])
    for sheet in wb:
        sheet.freeze_panes = "B2"
        for cell in sheet[1]:
            cell.font = Font(bold=True,color="FFFFFF")
            cell.fill = PatternFill("solid",fgColor="24435B")
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = 55 if col[0].column == 1 else 45
    wb.save(path)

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
