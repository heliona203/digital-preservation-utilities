# Digital Preservation Standard Operating Procedure

**Version:** 1.3
**Status:** Released
**Purpose:** Administrative preparation and isolated online-content acquisition.

## 1. Workstation separation

Run the Python administrative application only on the regular work computer. Do not install or run it on the dedicated evidence preservation workstation. Transfer the initial preparation ZIP using approved Outlook/pCloud procedures; close those interfaces before evidence collection.

## 2. Preparation and verification

Prepare the numbered ZIP with the maintained acquisition workbook, administrative instructions, this released SOP, and the evidence folder structure. Calculate the ZIP SHA-256 independently using native PowerShell on the administrative computer. Copy the complete Outlook instructions, including full native PowerShell commands, and send the reference to the designated custodian. Transfer only the original ZIP. On the preservation laptop, independently verify the ZIP hash against the emailed reference; stop if it does not match. Scan with Windows Defender, extract, and visually inspect administrative contents and empty evidence folders.

## 3. Workstation documentation and preservation sessions

Run the emailed environment command and review any NOT DETECTED results. At the **beginning of each preservation work session** (when the investigator sits down ready to conduct preservation-related work), run the emailed `03_clock.txt` command and enter **S** or **Start**. At the **end of that session**, run the same command and enter **E** or **End**. Inputs are case-insensitive; invalid input prompts again. The command does not modify system time. Each run records a workstation-reported local and UTC session timestamp, the computer and time zone, the Windows time service status, its time source and an external NIST comparison. Review errors, exit codes and clock offsets; a saved log is not evidence of a successful synchronization or a certified timestamp.

Each execution automatically saves a new timestamped `Clock_Sync_Start_*.txt` or `Clock_Sync_End_*.txt` log under `06_Acquisition_Logs`; earlier logs must not be overwritten. Start and End represent the **overall preservation work session**, not the exact moment an individual Hunchly capture began or ended. Multiple sessions, including sessions on successive days, are permitted. Document the applicable session start/end times **manually** in the acquisition workbook. No Excel automation is permitted on the preservation laptop. Hunchly's individual capture records provide finer-grained timing.

## 4. Evidence acquisition

Confirm authorization and scope. Close Outlook/pCloud before collection and use approved acquisition tools as applicable. Preserve outputs in their respective folders. Record errors, restrictions, incomplete pages and other exceptions in the workbook. Review HAR exports for secrets and tokens and do not collect TLS secrets. No separate actual-acquisition-start/end PowerShell command is required.

## 5. Finalization and transfer

Finish the work session and preserve its End log before creating the final SHA-256 manifest. Save and close the workbook and all evidence outputs; ensure no files are modified afterward. Generate the emailed manifest using native PowerShell; it includes finalized administrative records and all prior session clock logs. The manifest cannot include itself or logs created after the seal; maintain separate custody/integrity checks for those later records. Email the manifest SHA-256 separately and independently verify transferred contents at their destination.

## 6. Limits and validation

Hashes prove byte equality, not source authenticity or admissibility. PowerShell logs, Excel files and local workstation clocks can be modified; this process does not provide independently certified timestamps. Review emailed scripts against the approved Git revision and test with dummy acquisitions on Windows before client use. Never retroactively modify a released SOP; publish a new version.
