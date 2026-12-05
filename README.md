# Digital Preservation Utilities v1.0
Windows-oriented administrative helper. One logical target per acquisition session. No network requests or cryptographic operations are performed by Python.

## Setup
- Install Python 3.10+ with Tkinter, Excel, and OpenSSL available on PATH. Windows PowerShell and curl.exe are used manually.
- Run `python utility.py` or double-click `launch.cmd`.
- Obtain and authenticate FreeTSA certificates from https://freetsa.org/index_en.php (https://freetsa.org/files/cacert.pem and https://freetsa.org/files/tsa.crt). Verify fingerprints using a trusted source; retain the applicable certificates and validation information. Copy both into each session's 07_Integrity_Verification before verification.
- Confirm firm approval of FreeTSA and evidence storage. FreeTSA is an external service, not proof of content authenticity or guaranteed legal acceptance.

## Workflow
1. Initialize a new session. Complete the Excel record manually. Follow the checklist; save exports in their designated folders. Close Outlook before capture. Do not collect TLS secrets. Sanitized HAR may still contain sensitive information.
2. Generate start/end clock logs using the helper. Inspect outputs for actual synchronization and errors.
3. Finalize evidence and technical logs, close files, and review scope and quality. The editable session workbook is deliberately excluded from the manifest; retain it and document corrections. Temporary Excel lock files are excluded. Do not use junctions/symlinks in evidence folders.
4. Copy and execute each generated command individually in PowerShell. Inspect results and stop on any failure. Do not rerun over existing integrity artifacts; retain failed attempts and document retries in a separate location. The helper does not execute or validate commands.
5. Generate manifest, request, submit, inspect and verify. Confirm BOTH OpenSSL checks pass. The timestamp binds the manifest digest, not the truth of the captured content. Preserve the request, response, certificates, verification output and relevant certificate status/policy records.
6. Transfer the complete package to approved storage, select the destination session folder in the helper, run hash comparison, and verify timestamp again (use a separate working location for new verification logs; do not overwrite originals). Hash comparison checks listed files, not unexpected additions. Document transfer and custody in Excel and retain prior versions/corrections. Keep originals and backups per policy.

## Validation before client use
Test with dummy files, including paths with spaces and apostrophes, a deliberately altered file, missing file, invalid TSA response, and existing session folder. Confirm the GUI, PowerShell commands, timestamp certificate trust and capture tools on your actual Windows workstation. This starter repository has not been end-to-end tested on Windows or against live FreeTSA. No claim of forensic certification or legal admissibility is made.
