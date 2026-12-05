"""PySide6 user interface for administrative preparation (not acquisition)."""
import os
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QPlainTextEdit,
    QHeaderView)
from app.config import load_config
from app.database import Registry
from app.package import build, safe_name, validate_url
from app.sop import highest_released_sop

class AdminWindow(QMainWindow):
    def __init__(self, registry=None, config=None):
        super().__init__()
        self.registry = registry or Registry(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DigitalPreservationAdmin" / "registry.sqlite3")
        self.config = config if config is not None else load_config()
        self.setWindowTitle("Digital Preservation Utilities — Administrative preparation")
        self.resize(1000,780)
        self.setStyleSheet("QGroupBox { font-weight: bold; margin-top: 10px; } QGroupBox::title { subcontrol-origin: margin; } QPushButton { padding: 6px 12px; } QLineEdit, QComboBox { padding: 5px; }")
        center = QWidget()
        layout = QVBoxLayout(center)
        layout.setSpacing(12)
        self.setCentralWidget(center)
        case_box = QGroupBox("Case")
        case_row = QHBoxLayout(case_box)
        self.case_select = QComboBox()
        self.case_select.setEditable(True)
        self.case_select.setInsertPolicy(QComboBox.NoInsert)
        self.case_select.setPlaceholderText("Select or search for a case")
        self.case_select.currentIndexChanged.connect(self.refresh_history)
        self.case_select.lineEdit().textEdited.connect(self.refresh_history)
        case_row.addWidget(self.case_select, 1)
        add = QPushButton("+ New case")
        add.clicked.connect(self.add_case)
        case_row.addWidget(add)
        layout.addWidget(case_box)
        form_box = QGroupBox("New acquisition")
        form = QFormLayout(form_box)
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://example.com/")
        form.addRow("Target URL",self.url)
        self.investigator = QLineEdit(self.config.get("investigator",""))
        self.investigator.setReadOnly(True)
        self.investigator.setPlaceholderText("Set investigator in config.json")
        form.addRow("Investigator (local config)",self.investigator)
        folder_row = QHBoxLayout()
        self.destination = QLineEdit(self.registry.get("output", self.config.get("default_output_directory","")))
        folder_row.addWidget(self.destination,1)
        browse_button = QPushButton("Browse…")
        browse_button.clicked.connect(self.browse)
        folder_row.addWidget(browse_button)
        form.addRow("Save ZIP to",folder_row)
        try:
            version,_ = highest_released_sop()
            self.sop_label = QLabel(f"Released SOP v{version} (automatic)")
        except FileNotFoundError:
            self.sop_label = QLabel("No released SOP found — preparation disabled")
        form.addRow("Procedure",self.sop_label)
        prepare_button = QPushButton("Prepare ZIP")
        prepare_button.clicked.connect(self.prepare)
        form.addRow("",prepare_button)
        layout.addWidget(form_box)
        history_box = QGroupBox("Acquisition history")
        history_layout = QVBoxLayout(history_box)
        self.history = QTableWidget(0,3)
        self.history.setHorizontalHeaderLabels(["ID","Target URL","Status"])
        self.history.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        self.history.setSelectionBehavior(QTableWidget.SelectRows)
        self.history.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history.setSortingEnabled(True)
        history_layout.addWidget(self.history)
        status_button = QPushButton("Update selected status")
        status_button.clicked.connect(self.update_status)
        history_layout.addWidget(status_button)
        layout.addWidget(history_box,1)
        output_box = QGroupBox("Preparation instructions")
        output_layout = QVBoxLayout(output_box)
        self.instructions = QPlainTextEdit()
        self.instructions.setReadOnly(True)
        output_layout.addWidget(self.instructions)
        copy_row = QHBoxLayout()
        self.last_hash = ""
        self.last_mail = ""
        self.copy_hash_button = QPushButton("Copy PowerShell command")
        self.copy_hash_button.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.last_hash))
        self.copy_mail_button = QPushButton("Copy Outlook reference")
        self.copy_mail_button.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.last_mail))
        for button in (self.copy_hash_button,self.copy_mail_button):
            button.setEnabled(False)
            copy_row.addWidget(button)
        output_layout.addLayout(copy_row)
        layout.addWidget(output_box)
        self.reload_cases(self.registry.get("last_case",""))

    def reload_cases(self,current=""):
        self.case_select.blockSignals(True)
        self.case_select.clear()
        self.case_select.addItem("",None)
        for number,name in self.registry.cases():
            self.case_select.addItem(f"{number} — {name}",(number,name))
        index = self.case_select.findText(current)
        self.case_select.setCurrentIndex(max(index,0))
        self.case_select.blockSignals(False)
        self.refresh_history()

    def selected_case(self):
        text = self.case_select.currentText().strip()
        for number,name in self.registry.cases():
            if text == f"{number} — {name}":
                return number,name
        return None

    def add_case(self):
        number,ok = QInputDialog.getText(self,"New case","Case number")
        if not ok: return
        name,ok = QInputDialog.getText(self,"New case","Case name")
        if not ok: return
        try:
            number = safe_name(number.strip())
            name = safe_name(name.strip())
            self.registry.add_case(number,name)
        except Exception as exc:
            QMessageBox.warning(self,"Cannot create case",str(exc))
            return
        self.reload_cases(f"{number} — {name}")

    def browse(self):
        directory = QFileDialog.getExistingDirectory(self,"Select ZIP save directory",self.destination.text())
        if directory: self.destination.setText(directory)

    def refresh_history(self,*_):
        self.history.setSortingEnabled(False)
        self.history.setRowCount(0)
        selected = self.selected_case()
        if selected:
            for number,url,status,_package in self.registry.rows(selected[0]):
                row = self.history.rowCount()
                self.history.insertRow(row)
                id_cell = QTableWidgetItem(f"{number:03d}")
                id_cell.setData(Qt.UserRole,number)
                for col,item in enumerate((id_cell,QTableWidgetItem(url or ""),QTableWidgetItem(status or ""))):
                    self.history.setItem(row,col,item)
        self.history.setSortingEnabled(True)

    def prepare(self):
        selected = self.selected_case()
        if selected is None:
            QMessageBox.warning(self,"Case required","Select an existing case before preparing a ZIP")
            return
        case,name = selected
        url = self.url.text().strip()
        destination = self.destination.text().strip()
        investigator = self.investigator.text().strip()
        number = None
        try:
            if not destination: raise ValueError("Choose the output folder")
            if not investigator: raise ValueError("Set investigator in config.json first")
            validate_url(url)
            highest_released_sop()
            number = self.registry.reserve(case,url)
            package = build(destination,case,name,number,url,investigator)
            self.registry.status(case,number,"Prepared",str(package))
            self.registry.set("last_case",f"{case} — {name}")
            self.registry.set("output",destination)
            quoted = str(package).replace("'","''")
            self.last_hash = f"Get-FileHash -Algorithm SHA256 -LiteralPath '{quoted}'"
            self.last_mail = f"Case {case}; Acquisition {number:03d}; ZIP {package.name}; SHA-256: [paste result]"
            self.instructions.setPlainText(f"ZIP: {package}\n\n{self.last_hash}\n\nOutlook: {self.last_mail}")
            self.copy_hash_button.setEnabled(True)
            self.copy_mail_button.setEnabled(True)
            self.refresh_history()
        except Exception as exc:
            if number is not None:
                self.registry.status(case,number,"Preparation failed")
                self.refresh_history()
            QMessageBox.warning(self,"Preparation failed",str(exc))

    def update_status(self):
        selected = self.selected_case()
        row = self.history.currentRow()
        if selected is None or row < 0:
            QMessageBox.information(self,"Select acquisition","Select a history row first")
            return
        item = self.history.item(row,0)
        if item is None: return
        number = item.data(Qt.UserRole)
        status,ok = QInputDialog.getItem(self,"Administrative status",f"Acquisition {number:03d}",("Collected","Archived","Cancelled"),0,False)
        if ok:
            self.registry.status(selected[0],number,status)
            self.refresh_history()

def main():
    app = QApplication.instance() or QApplication([])
    window = AdminWindow()
    window.show()
    app.exec()
