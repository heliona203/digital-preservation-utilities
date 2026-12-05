# Digital Preservation Standard Operating Procedure

**Version:** 1.3
**Status:** Released
**Purpose:** Administrative preparation and isolated online-content acquisition.

## 1. Workstation separation

Run the Python administrative application only on the regular work computer. Do not run or install it on the dedicated evidence preservation workstation. Use Outlook/pCloud for initial package transfer; close these interfaces before collection.

## 2. Preparation and verification

Prepare the numbered ZIP containing a standard acquisition workbook, administrative instructions, this released SOP and empty evidence directories. Independently calculate its SHA-256 using native Windows PowerShell on the regular computer. Paste the resulting hash into the administrative UI for format validation only. Copy the generated complete Outlook email (including the full reviewed PowerShell commands) and send it to the designated custodian. Upload only the original ZIP to approved storage. The case-folder label appears in the email but is not itself hashed.

On the preservation laptop, download the ZIP and independently verify its reference SHA-256 with the emailed native PowerShell command. Retain its automatic verification log; stop on mismatch. Scan the ZIP with Windows Defender, extract into a new acquisition directory, and briefly inspect the extracted administrative files and empty evidence directories in File Explorer. **No separate programmatic ZIP inventory-whitelist procedure is required.**

## 3. Automated workstation and clock documentation

Run the emailed environment command to create an automatic log in 06_Acquisition_Logs containing computer name, Windows/PowerShell/network information and best-effort versions of Chrome, Hunchly, OBS, Excel and other tools. Treat NOT DETECTED as an exception requiring review, not a version guess. Run the clock command with Start before acquisition and End after acquisition; each automatically saves a log. Inspect clock sources, synchronization status and reported offsets. These commands do not alter the clock or certify its accuracy.

## 4. Evidence acquisition

Confirm authorization and capture scope. Routine packet capture is omitted because the objective is online-content preservation, not network analysis. If network evidence is specifically required, use a separately approved procedure. Existing acquisitions retain their original SOP and commands. Use Hunchly, OBS, Chrome DevTools and native downloads as applicable. Run the emailed timestamp command at the actual beginning and end of collection. Save collection outputs in their respective evidence folders. Document incomplete pages, errors, exceptions, access limitations and other relevant observations in the workbook. Do not collect TLS secrets; review exported HAR data for sensitive credentials and tokens.

## 5. Finalization and transfer

Stop all tools and save outputs. Finalize the workbook and close any files that could change. Generate a SHA-256 manifest using the emailed native PowerShell command. The manifest includes evidence and finalized administrative documents, including the workbook, prior verification and environment logs. It cannot hash itself, and logs produced after the manifest (such as its generation log and destination verification logs) are separately retained and outside its initial seal. Email the manifest SHA-256 to the custodian separately. Transfer all materials to approved storage and independently verify destination files against that emailed reference.

## 6. Limits

Hashes demonstrate byte equality, not source authenticity, trusted timestamps or legal admissibility. Automatically generated text logs and SQLite/Excel files are editable. Before client use, review emailed command content against an approved repository revision, test the commands with dummy data in Windows and document results. Do not change an existing released SOP: publish a higher version.
