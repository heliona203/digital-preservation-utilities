# Digital Preservation Standard Operating Procedure

**Version:** 1.1  
**Status:** Released  
**Purpose:** Administrative preparation and isolated online-content acquisition. Follow independently reviewed `command_templates/` procedures at the approved commit.

## 1. Workstation separation

Perform administrative case setup and ZIP preparation only on the regular work computer. Use a separate isolated preservation workstation for actual collection. The collection workstation does not need Python or the admin application.

## 2. Administrative preparation

Select the case, enter the target URL, and generate a new numbered ZIP with empty folders, the acquisition workbook and this SOP. The investigator is taken from gitignored local configuration. Calculate the ZIP SHA-256 *manually* with native PowerShell on the administrative machine. Send the reference hash, case/acquisition identifier, and ZIP filename through company Outlook, preferably to a separate custodian. Save the ZIP directly in the chosen directory; no outer case folder is generated. Paste the manually calculated hash into the administrative interface for format checking only. Send the complete reference email including the intended case folder name as an organizational label. Upload only the exact hashed ZIP through an approved channel.

## 3. Verify before collection

On the preservation workstation, compare the downloaded ZIP's SHA-256 against the independently retained reference before extraction. Inspect archive members, scan with Windows Defender, and extract into a new directory. Confirm all acquisition and integrity directories are empty. Preserve the original ZIP and verification log. Close pCloud and Outlook prior to collecting. Record the workstation, time zone, clock source, Windows version, tool versions and any exceptions.

## 4. Acquire and document

Use approved tools as applicable: Hunchly, OBS, Wireshark, browser DevTools, native downloads. Record actual UTC start/end times and observable coverage in the workbook. Follow client authorization and collection instructions; a target URL is not itself authorization. Do not capture TLS decryption secrets. Sanitize HAR exports carefully: headers, bodies and cookies can contain sensitive information. Record gaps, failures and exceptions contemporaneously.

## 5. Finalize evidence and transfer

Stop and save recording and collection outputs. Review file completeness, then generate the evidence manifest with the independently reviewed native PowerShell procedure. Calculate and communicate the manifest SHA-256 to the custodian via Outlook. Transfer the completed package manually to approved storage and verify destination hashes and completeness. Document custody and retain validation logs.

## 6. Limits and review

Hash agreement proves byte equality, not authenticity of the source website, correctness of capture, trusted time, or download provenance. Workbook and SQLite registry are editable administrative records, not immutable forensic logs. The procedural command templates must be independently reviewed and tested on Windows before client work. Follow `docs/VALIDATION.md`. Do not silently revise released SOP files; publish a newly numbered version instead.
