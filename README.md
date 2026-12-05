# Digital Preservation Utilities 2.2

This PySide6 desktop application runs on the **regular administrative Windows computer only**. It prepares numbered ZIPs; it never captures evidence, runs PowerShell, visits websites or transfers files. No Python is required on the acquisition laptop.

## Setup

1. Install Python 3.10+ and run `python -m pip install -r requirements.txt`.
2. Copy `config.example.json` to `config.json`, enter the investigator name and optionally a default ZIP save directory. The local config is gitignored.
3. Launch with `launch.cmd`. Select or create a case, enter the Target URL, choose **Save ZIP to**, and click **Prepare ZIP**. There is no separate case confirmation.
4. The ZIP is saved directly to the selected directory, with case number, acquisition ID, hostname and date in its filename. No outer case folder is created.
5. Copy the PowerShell command, open Windows PowerShell, paste and execute manually. Paste the returned 64-character hash into the utility (format validation only).
6. Copy the complete Outlook reference email, paste its subject and body into Outlook, and send to the custodian. The intended case folder name is included for organization only.
7. Upload only the exact hashed ZIP to approved pCloud storage. Independently verify it on the preservation workstation before extraction.

Description, Scope and Planned Date are **removed entirely** from preparation forms, new Excel workbooks, ZIP metadata and package instructions. Actual UTC preparation time is recorded automatically; actual acquisition times belong in the workbook on the collection computer. The standalone, tracked `templates/Acquisition_Session_Record.xlsx` template is preserved, and only designated cells are populated.

## Released SOP selection

The program selects the highest numeric released `docs/SOP/SOP_vN.N.md` (1.10 ranks higher than 1.9); drafts do not match. Missing released SOP blocks preparation. The exact selected SOP is included in `00_Preparation/` and its version is written into Excel. Published versions should remain unchanged.

## Legacy database migration

On first launch, the legacy acquisition table is backed up to a SQLite `.bak` file **before** dropping obsolete Description and Scope columns. Case and acquisition IDs, URLs, package paths, statuses, timestamps and event history remain. Old ZIPs and workbooks are untouched. Operational information remains outside this public repo.

## Isolated workstation

On the dedicated preservation laptop, independently verify the reference ZIP hash, inspect archive inventory, scan using Defender, extract to a new folder and verify evidence directories are empty before collection. Use only reviewed command templates from the approved commit; close transfer interfaces before collecting. After capture, create and verify an evidence manifest with native PowerShell, record custody and verify transferred package contents. Do not capture TLS secrets. Sanitized HAR may still contain sensitive material.

The administrative registry and workbook are editable, not tamperproof evidence logs; hashes establish byte equality but do not prove authenticity. **Validate on Windows and review independently before client use**. See `docs/VALIDATION.md`.
