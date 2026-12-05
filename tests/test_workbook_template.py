"""Verify that preparation changes only the approved input cells."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from openpyxl import load_workbook
from app.workbook_builder import TEMPLATE, PREPARATION_CELLS, workbook

class TemplateTests(unittest.TestCase):
    def test_only_designated_values_change(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "record.xlsx"
            fields = {key: "=literal" for key in PREPARATION_CELLS}
            workbook(path, fields)
            before = load_workbook(TEMPLATE)
            after = load_workbook(path)
            self.assertEqual(before.sheetnames, after.sheetnames)
            for sheet in before:
                other = after[sheet.title]
                for row in sheet:
                    for cell in row:
                        expected = "=literal" if sheet.title == "Session Information" and cell.coordinate in PREPARATION_CELLS.values() else cell.value
                        self.assertEqual(other[cell.coordinate].value, expected)
                        self.assertEqual(other[cell.coordinate].style_id, cell.style_id)
                        self.assertNotEqual(other[cell.coordinate].data_type, "f")
            self.assertEqual(str(before["Procedural Checklist"].data_validations), str(after["Procedural Checklist"].data_validations))
            before.close()
            after.close()
