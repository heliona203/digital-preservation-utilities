# Digital Preservation Utilities 2.3

This PySide6 application is for the regular administrative Windows computer only. It prepares numbered ZIPs and an Outlook reference email; it does not capture evidence, execute PowerShell, visit target sites or transfer files. No Python is needed on the preservation laptop.

## Preparation

1. Install Python 3.10+, then install requirements with python -m pip install -r requirements.txt.
2. Copy config.example.json to the gitignored config.json. Enter the investigator and optionally a default ZIP save directory.
3. Launch using launch.cmd. Select or create a case, enter the target URL, choose the ZIP output directory and click Prepare ZIP.
4. A single ZIP appears directly in the selected directory. Its filename includes the case number, acquisition ID, hostname and preparation date. No outer case folder is created.
5. Copy the generated hash command and run it manually in native Windows PowerShell. Paste the resulting SHA-256 into the utility for FORMAT VALIDATION ONLY.
6. Click Copy complete Outlook email. The email includes case identifiers, the ZIP reference hash, the intended case folder, the package preparation commit and the COMPLETE CONTENTS of the native PowerShell command templates from command_templates. Send the email via Outlook to the designated custodian.
7. Upload only the original hashed ZIP to approved pCloud storage.

## Acquisition laptop

Routine acquisition uses Hunchly, OBS, Chrome DevTools (sanitized HAR) and native downloads as applicable. Packet capture is outside this workflow. Folder numbering retains a gap to preserve existing paths. For older acquisitions, retain and use their original SOP and emailed commands.

1. Download ZIP and independently verify its SHA-256 against the emailed reference using the emailed native PowerShell command. Verification automatically saves a timestamped PASS/FAIL text log beside the ZIP. Do not continue after failure.
2. Scan with Microsoft Defender, extract to a new folder, briefly visually review administrative files and confirm the evidence folders are empty. No separate scripted archive inventory inspection is required.
3. Use the emailed environment command to record Windows, network and best-effort software versions. NOT DETECTED indicates an unresolved version rather than absence. Run the emailed 03_clock.txt command when you begin a preservation work session (S/Start), and again when you finish it (E/End). Each run saves a non-overwriting Clock_Sync_Start/End log to 06_Acquisition_Logs, containing local/UTC session time and clock checks; it does not alter or independently certify the clock.
4. Close Outlook/pCloud before collection and collect with approved acquisition tools. Repeat the clock command for additional sessions, and manually enter session times into the workbook. Hunchly captures supply individual capture timestamps. No separate acquisition-time command or automatic Excel update is used. Record exceptions in the workbook.
5. Save/close the finalized workbook and all outputs. Generate SHA-256_Manifest.csv via emailed PowerShell. It includes the finalized workbook, preparation materials and all prior logs as well as evidence.
6. Send the MANIFEST SHA-256 to the custodian via a separate Outlook email. Transfer completed materials and verify at the destination using the emailed native PowerShell command. Destination verification saves a PASS/FAIL log.

The manifest cannot include itself, and subsequent manifest-generation and destination verification logs are outside that snapshot; retain them separately and make a further integrity checkpoint if needed. Commands are TEXT ONLY and must be reviewed before being pasted into native PowerShell. All generated administrative logs are editable, not tamperproof.

## Automatic SOP selection

The application automatically selects the highest numeric released docs/SOP/SOP_vN.N.md (numeric version ordering; drafts excluded), copies the exact file to the ZIP and records its version in Excel. Missing released SOP blocks preparation. Do not alter previous released versions.

## Database migration

Initial migration backs up legacy SQLite before removing Description and Scope; records and statuses remain. Planned Date is not created. Local registry data and configuration are not committed. Previous ZIPs and workbooks are unchanged.

## Validation

Before client use, independently review command templates and test ZIP verification, software detection, clock comparison, manifest generation and destination verification on Windows with dummy materials. See docs/VALIDATION.md. Hash agreement proves file equality, not webpage authenticity, certified timestamps or legal admissibility. Do not capture TLS secrets; inspect sanitized HAR exports for residual sensitive information.
