# Digital Preservation Utilities 2.5

An administrative-only PySide6 tool for preparing subject-level batches of online-content preservation acquisitions. The admin application does not visit target URLs, capture evidence, execute PowerShell, or transfer files. On the dedicated preservation Windows workstation, use **native PowerShell only**; no Python installation or Excel automation is necessary.

## Administrative preparation

1. Install Python 3.10+ and `pip install -r requirements.txt`. Copy `config.example.json` to gitignored `config.json`, setting the investigator and optional default output directory. Launch `launch.cmd`.
2. Select or create a case. Paste arbitrary research notes, emails or multiple links into the input area and choose **Extract URLs for review**. Edit the extracted list (one HTTP(S) link per line) and confirm before preparation. The parser accepts scheme URLs, `www.` and bare domains; it preserves links without visiting them.
3. Existing URLs registered under that case trigger an explicit confirmation to permit intentional re-acquisition. Each preparation allocates a new `PKG-###` and one `ACQ-###` per URL, without reusing cancelled/failed IDs.
4. **Prepare ZIP** creates `<output>/Case Number - Case Name/PKG-###/Case Number - Case Name.zip`. The ZIP itself contains the subject folder, package-scoped preparation records in `00_Shared/PKG-###`, and only the new `ACQ-###` folders. Each acquisition contains its own `06_Acquisition_Logs/Acquisition_Session_Record.xlsx` ; the SOP version reference and generation metadata reside in the shared package folder.
5. Independently run the displayed native PowerShell ZIP-hash command on the administrative computer. Paste the SHA-256 into the app for **format validation only**, then copy the full Outlook reference email with all PowerShell commands and the reference hash. Transfer only the original ZIP using approved pCloud procedures.

## Preservation workstation: Downloads-based workflow

1. Save the ZIP to `Downloads/Case Number - Case Name.zip`. If a prior preparation ZIP of the same name is present, **archive the old verified ZIP by package ID without overwriting** before downloading another. The verifier defaults to Downloads and requests a full path if missing.
2. Independently verify the ZIP SHA-256 against the Outlook reference; preserve its timestamped PASS/FAIL log. Stop if it fails.
3. Run the emailed **safe-extraction** PowerShell command, which rechecks the hash, stages extraction, checks archive paths and existing filesystem paths, and merges new folders into `Downloads/Case Number - Case Name/`. Never overwrite previous `ACQ-###` data or `00_Shared` records. On a collision, stop and investigate; do not force extraction.
4. Run the combined session command **S** at the beginning of each overall preservation work session. It creates `00_Shared/SESSION-###/Environment.txt` and `Clock_Sync_Start.txt`, including Hunchly desktop/Chrome extension, application versions, network configuration and time-source checks. Run **E** when ending the work session to save `Clock_Sync_End.txt`. Each new session needs a new S run; unclosed sessions are flagged, not silently ended. Review detection and clock errors.
5. Collect approved evidence using Hunchly, OBS, sanitized HAR and native downloads in the corresponding ACQ folders. A single session can cover multiple acquisitions; an acquisition can cover multiple sessions. **Manually** list the applicable SESSION IDs in each acquisition workbook; session start/end timestamps are recorded by the PowerShell command in the shared `Clock_Sync_Start.txt` and `Clock_Sync_End.txt` files. Do not duplicate these timestamps in Excel.
6. Save and close finalized evidence and workbook, then generate the per-ACQ `SHA256_Manifest.csv` with the emailed command. Identify all applicable SESSION IDs when prompted. It hashes an acquisition's `Session_References.csv`, which in turn binds the specific shared environment/start/end logs by SHA-256. A new session does not change past manifests.
7. Email the manifest SHA-256 separately. Transfer each ACQ and the referenced shared SESSION directories together, retaining the subject directory hierarchy. At the destination, select the transferred ACQ folder and verify all ACQ files and its session references against the separately emailed manifest digest.

The Excel workbook contains three sheets: **Session Information**, **Procedural Checklist**, and **Notes**. Environment details and session start/end timestamps are not manually duplicated into Excel; keep the applicable SESSION IDs as references to the shared logs. Source Hunchly evidence spanning several targets must be cross-referenced honestly, not duplicated as if independently captured.

## Safeguards

PowerShell scripts are emitted as full text in the Outlook email; review before running. Logs are editable records and clocks are not independently certified. Hashes verify byte identity, **not** authenticity, investigator conduct, or admissibility. Avoid TLS secrets and remove sensitive HAR tokens. Legacy ZIPs/workbooks retain their original SOP and matching commands: do not use the new safe-extraction procedure on old layouts.

The application selects the highest numeric released `docs/SOP/SOP_vN.N.md` automatically (currently 1.5). The original `templates/Acquisition_Session_Record.xlsx` remains unchanged for legacy acquisitions; the updated maintained workbook is `templates/Acquisition_Session_Record_v2.xlsx`. Before client use, exercise extraction, clock/session state management, tool detection, manifest and destination checks on an actual Windows workstation using dummy data.

### Descriptive acquisition folders
New folders use `ACQ-001 - example.com_profile`. The label includes hostname and path, replaces Windows-prohibited characters, and is capped at 50 UTF-16 units. Query strings, fragments and URL credentials are excluded from folder names to avoid exposing tokens; the complete URL remains in the workbook and preparation metadata. Older ID-only folders remain supported. Enter the numeric ID for manifest generation; duplicate IDs are rejected during extraction. Keep the subject and destination paths short because Windows legacy path limits still apply.

Package generation metadata (SOP version, preparation UTC, utility version, Git commit and working tree status, repository and ZIP name) is recorded in `00_Shared/PKG-###/Package_Information.txt`. Workstation identity is recorded in the shared session environment log, not Excel. The SOP itself remains in GitHub and is not copied into the ZIP. Session clock procedures are not duplicated in the acquisition checklist.
