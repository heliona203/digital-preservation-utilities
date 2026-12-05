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
from app.package import build_batch, safe_name
from app.url_extract import extract_urls
from app.sop import highest_released_sop
from app.transfer import hash_command, normalize_hash, package_sop, reference_email

class AdminWindow(QMainWindow):
    def __init__(self, registry=None, config=None):
        super().__init__()
        self.registry = registry or Registry(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DigitalPreservationAdmin" / "registry.sqlite3")
        self.config = config if config is not None else load_config()
        self.setWindowTitle("Digital Preservation Utilities — Administrative preparation")
        self.resize(1000,900)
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
        form_box = QGroupBox("New preparation package")
        form = QFormLayout(form_box)
        self.raw_urls = QPlainTextEdit()
        self.raw_urls.setPlaceholderText("Paste emails, research notes, or any text containing URLs.")
        self.raw_urls.setMaximumHeight(120)
        form.addRow("Paste research text", self.raw_urls)
        self.review_urls = QPlainTextEdit()
        self.review_urls.setPlaceholderText("Extracted URLs appear here; edit one URL per line before preparing.")
        self.review_urls.setMaximumHeight(110)
        extract_button = QPushButton("Extract URLs for review")
        extract_button.clicked.connect(self.extract)
        form.addRow("", extract_button)
        form.addRow("Review URLs (editable)", self.review_urls)
        self.raw_urls.textChanged.connect(self.review_urls.clear)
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
        output_box = QGroupBox("After preparing ZIP — complete these steps")
        output_layout = QVBoxLayout(output_box)
        self.instructions = QPlainTextEdit()
        self.instructions.setReadOnly(True)
        self.instructions.setMaximumHeight(100)
        self.instructions.setPlaceholderText("Prepare a ZIP to begin.")
        output_layout.addWidget(self.instructions)
        self.transfer_context = None
        self.last_hash = ""
        output_layout.addWidget(QLabel("1. Copy command, open Windows PowerShell, paste and press Enter."))
        self.copy_hash_button = QPushButton("Copy PowerShell hashing command")
        self.copy_hash_button.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.last_hash))
        output_layout.addWidget(self.copy_hash_button)
        output_layout.addWidget(QLabel("2. Paste the returned SHA-256 (64 hexadecimal characters)."))
        self.digest = QLineEdit()
        self.digest.setPlaceholderText("Paste PowerShell hash here")
        self.digest.textChanged.connect(self.validate_digest)
        output_layout.addWidget(self.digest)
        self.digest_status = QLabel("Format check only — the utility does not calculate or verify the hash.")
        output_layout.addWidget(self.digest_status)
        output_layout.addWidget(QLabel("3. Copy the Outlook email containing the PowerShell commands; send to custodian."))
        self.copy_mail_button = QPushButton("Copy complete Outlook email")
        self.copy_mail_button.clicked.connect(self.copy_email)
        output_layout.addWidget(self.copy_mail_button)
        transfer = QLabel("4. Upload only the hashed ZIP via pCloud. On the preservation laptop, verify using emailed PowerShell, safely extract into Downloads, and follow the referenced SOP in GitHub.")
        transfer.setWordWrap(True)
        output_layout.addWidget(transfer)
        self.copy_hash_button.setEnabled(False)
        self.copy_mail_button.setEnabled(False)
        self.digest.setEnabled(False)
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

    def validate_digest(self, *_):
        try:
            normalize_hash(self.digest.text())
            valid = self.transfer_context is not None
        except ValueError:
            valid = False
        self.copy_mail_button.setEnabled(valid)
        self.digest_status.setText("Valid format only — hash correctness is not verified." if valid else
            "Paste exactly 64 hexadecimal characters; no hash is calculated here.")

    def copy_email(self):
        if self.transfer_context is None:
            return
        try:
            email = reference_email(*self.transfer_context, self.digest.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid hash", str(exc))
            return
        QGuiApplication.clipboard().setText(email)

    def extract(self):
        urls = extract_urls(self.raw_urls.toPlainText())
        self.review_urls.setPlainText("\n".join(urls))
        if not urls:
            QMessageBox.information(self, "No links found",
                                    "Paste URLs or recognizable web addresses, then review the extracted list.")

    def prepare(self):
        selected = self.selected_case()
        if selected is None:
            QMessageBox.warning(self, "Case required", "Select an existing case before preparing a ZIP")
            return
        case, name = selected
        destination = self.destination.text().strip()
        investigator = self.investigator.text().strip()
        self.transfer_context = None
        self.last_hash = ""
        self.digest.clear()
        self.digest.setEnabled(False)
        self.copy_hash_button.setEnabled(False)
        self.copy_mail_button.setEnabled(False)
        self.instructions.clear()
        package_id, acquisitions = None, []
        try:
            if not destination:
                raise ValueError("Choose the output folder")
            if not investigator:
                raise ValueError("Set investigator in config.json first")
            if not self.review_urls.toPlainText().strip():
                self.extract()
            urls = extract_urls(self.review_urls.toPlainText())
            if not urls:
                raise ValueError("No valid HTTP(S) URLs found")
            # Only create a batch after the investigator has reviewed all URLs.
            preview = "\n".join(urls)
            if QMessageBox.question(self, "Confirm target URLs",
                    f"Prepare {len(urls)} acquisition(s)?\n\n{preview}",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
            existing = {url for _number, url, _status, _path in self.registry.rows(case)}
            duplicates = [url for url in urls if url in existing]
            if duplicates and QMessageBox.question(self, "Previously registered links",
                    "These URLs already appear under this case:\n\n" +
                    "\n".join(duplicates) + "\n\nCreate new acquisitions intentionally?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
            highest_released_sop()
            package_id, acquisitions = self.registry.reserve_batch(case, urls)
            package = build_batch(destination,case,name,acquisitions,investigator,package_id)
            self.registry.package_status(case,package_id,"Prepared",str(package))
            for number,_url in acquisitions:
                self.registry.status(case,number,"Prepared",str(package))
            self.registry.set("last_case",f"{case} — {name}")
            self.registry.set("output",destination)
            self.transfer_context = (case,name,package_id,acquisitions,investigator,package,package_sop(package))
            self.last_hash = hash_command(package)
            self.instructions.setPlainText(
                f"ZIP: {package}\nPackage {package_id}; acquisitions: " +
                ", ".join(f"ACQ-{n:03d}" for n,_ in acquisitions) +
                "\nFollow steps 1–4 below.")
            self.copy_hash_button.setEnabled(True)
            self.digest.setEnabled(True)
            self.refresh_history()
        except Exception as exc:
            if package_id is not None:
                self.registry.package_status(case,package_id,"Preparation failed")
                for number,_url in acquisitions:
                    self.registry.status(case,number,"Preparation failed")
                self.refresh_history()
            QMessageBox.warning(self, "Preparation failed", str(exc))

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
