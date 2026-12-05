# Digital Preservation Standard Operating Procedure

**Version:** 1.5  
**Status:** Released  
**Purpose:** Administrative preparation and isolated online-content acquisition with reusable subject folders and independent acquisition records.

## 1. Workstation separation
The PySide6 administrative program and SQLite registry run only on the normal administrative computer. The dedicated preservation workstation uses native PowerShell and approved collection tools; do not install Python or run the administrative program there. The administrative computer never visits the target URLs during preparation.

## 2. Subject-level preparation packages
Paste research notes or multiple URLs into the administrative application. Inspect and edit the extracted URL list before confirming. Each new preparation is assigned a non-reused `PKG-###` and non-reused `ACQ-###` identifiers under the selected case. The program creates **one ZIP named `Case Number - Case Name.zip`**, saved on the administrative computer under a unique `Case Number - Case Name/PKG-###/` directory to prevent local name collisions.

The ZIP contains a root `Case Number - Case Name/`, `00_Shared/PKG-###/`, and only the newly allocated `ACQ-###/` directories. Each ACQ directory has its own maintained Excel checklist, Hunchly/OBS/HAR/native output folders, acquisition logs and integrity verification folder. The released SOP and generation metadata are stored once in `00_Shared/PKG-###/`; each acquisition retains its package ID in Collection_Instructions.txt. Existing ACQ directories and previously packaged files are not included or modified.

Use native PowerShell on the administrative computer to calculate the ZIP SHA-256 and manually paste it into the application (format check only). Email the complete command reference and digest to the custodian. Transfer the original ZIP via approved transfer storage. Identically named ZIPs must remain distinct by package ID; archive an earlier ZIP before downloading a new one to Downloads, and never overwrite an earlier package.

## 3. Verification and safe extraction on preservation workstation
The ZIP is expected at `Downloads/Case Number - Case Name.zip` and the verifier prompts for a path only if it is not there. Compare the independently calculated SHA-256 with the emailed reference. **Stop on failure.** Verification writes a timestamped editable PASS/FAIL log next to the ZIP. After verification run the emailed **safe-extraction** PowerShell command, which rechecks the ZIP hash, inspects entry paths, extracts to a temporary staging folder under Downloads, checks for collisions, then merges only new paths into `Downloads/Case Number - Case Name/`. It does not overwrite prior acquisition evidence or shared package records. Stop and preserve the failure log if a collision or partial merge occurs. Do not use Explorer's overwrite prompts to resolve collisions.

## 4. Work sessions and environment logs
The subject folder has `00_Shared/SESSION-001/`, `SESSION-002/`, etc. Run the combined `03_clock.txt` command from the emailed reference at the **beginning of each overall preservation work session** and enter **S** or **Start**. This creates the next SESSION folder and writes a fresh `Environment.txt` **and** `Clock_Sync_Start.txt` there. Review missing-tool detections, errors and clock source/offset results. End the same session with **E** or **End**; the command writes `Clock_Sync_End.txt` to the uniquely open SESSION folder. If an earlier session was left open, do not invent an end timestamp; entering EXCEPTION when starting a new session creates an explicit prior-unclosed-session notice. If ending is ambiguous, stop and investigate.

Start and End refer to the investigator's overall work period, not each URL or capture. A session may cover multiple acquisitions and one acquisition may span multiple sessions. Manually enter applicable SESSION IDs and acquisition-specific notes in **each ACQ Excel workbook**. Session start/end timestamps are automatically written to the corresponding shared `Clock_Sync_Start.txt` and `Clock_Sync_End.txt` logs. Do not duplicate those timestamps in Excel. No Excel automation runs on the preservation workstation. Rerun the Start command (and therefore environment detection) at the beginning of every new session. Record significant mid-session changes rather than silently relying on an outdated snapshot. The clock comparison never adjusts the system clock or provides certified timestamps.

## 5. Acquisition, review and finalization
Collect only authorized content. Save Hunchly exports, OBS recordings, sanitized HAR files, and native files in the corresponding ACQ directory. If source capture tools store a common database spanning URLs, cross-reference the original shared Hunchly source rather than pretending the source was independently generated for each acquisition. Note gaps, restricted pages, errors and provenance in the workbook.

Complete and close the workbook and all evidence files. Only after all applicable work sessions have ended, run `04_manifest.txt` for one ACQ and specify every applicable SESSION ID. It creates `06_Acquisition_Logs/Session_References.csv` with hashes for that session's environment, start-clock and end-clock logs, and seals the acquisition directories and that references CSV in `07_Integrity_Verification/SHA256_Manifest.csv`. Each acquisition is sealed independently. Do not later modify files covered by that manifest.

Email the manifest SHA-256 separately. Transfer the ACQ folder **and** its referenced `00_Shared/SESSION-###/` folders together, retaining the subject-folder hierarchy. On the destination, select the transferred ACQ directory explicitly and run `05_verify_evidence.txt`, using the manifest digest from the separate email. It checks both the ACQ files and the referenced shared-session hashes. Retain post-manifest generation and verification logs separately; they are outside the original sealed snapshot. A later session does not invalidate an earlier acquisition's manifest because only selected shared paths are referenced.

## 6. Limits and compatibility
This procedure does not prove that a web page was genuine, that an investigator did not manipulate a page before capture, or that any record is independently certified. Native logs and Excel can be edited. Review PowerShell commands against the approved revision and test on Windows with dummy subjects before client use. **Do not apply this new packaging/extraction method to previously prepared legacy ZIPs.** Retain the original SOP and matching commands for older acquisitions. Do not modify released SOP versions retroactively.

Package generation metadata (SOP version, preparation UTC, utility version, Git commit and working tree status, repository and ZIP name) is recorded in `00_Shared/PKG-###/Package_Information.txt`. Workstation identity is recorded in the shared session environment log, not Excel.
