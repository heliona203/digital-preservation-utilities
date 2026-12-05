"""Populate only approved blank cells in the checked-in Excel template.

The template is a normal XLSX file that reviewers can open without Python.
All formatting, checklist rows and validation rules live in that file.
"""
from pathlib import Path
from openpyxl import load_workbook

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "Acquisition_Session_Record.xlsx"

# Explicit mapping: changing the template layout requires reviewing this map.
PREPARATION_CELLS = {
    "Case Number": "B2",
    "Case Name": "B3",
    "Acquisition ID": "B4",
    "Target URL": "B5",
    "Target Description": "B6",
    "Collection Scope": "B7",
    "Planned date": "B8",
    "Investigator": "B9",
    "SOP Version": "B10",
    "Preparation UTC": "B11",
    "Utility Version": "B12",
    "Git Commit": "B13",
    "Git Working Tree Status": "B14",
    "Repository": "B15",
    "Preparation ZIP": "B16",
}

def workbook(path, fields):
    """Load the approved template and fill only its designated input cells."""
    if set(fields) != set(PREPARATION_CELLS):
        raise ValueError("Preparation fields do not match the approved template.")
    if Path(path).exists():
        raise FileExistsError("Refusing to overwrite an existing workbook.")
    wb = load_workbook(TEMPLATE, keep_links=False)
    try:
        ws = wb["Session Information"]
        # Check every label and blank destination before changing anything.
        for label, address in PREPARATION_CELLS.items():
            cell = ws[address]
            if ws.cell(cell.row, 1).value != label or cell.value is not None:
                raise ValueError(f"Unexpected template layout or nonblank cell: {address}")
        for label, address in PREPARATION_CELLS.items():
            cell = ws[address]
            cell.value = str(fields[label])
            # Treat even strings starting with '=' as literal text, not formulas.
            cell.data_type = "s"
        wb.save(path)
    finally:
        wb.close()
