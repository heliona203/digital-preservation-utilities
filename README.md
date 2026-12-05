# Digital Preservation Utilities 2.0
Run this administrative application on the regular work computer only. Install Python 3.10+ and run `python -m pip install -r requirements.txt`, then launch.cmd. No Python is required on the acquisition laptop.

Confirm a case, prepare a ZIP, calculate its SHA-256 manually using the displayed native PowerShell command, upload to approved pCloud storage, and send the reference hash through company Outlook (preferably to a separate custodian). Keep operational data outside this public repository.

On the preservation laptop use the independently reviewed fixed procedures in command_templates, obtained from the approved commit before collection. Verify the ZIP before extraction; inspect the archive and scan with Defender; confirm all evidence directories are empty. Retain the original ZIP and verification log. Close transfer interfaces before acquisition. Use established collection tools; no TLS secrets. Sanitized HAR may still contain sensitive information.

After collection, finalize evidence and logs, generate the manifest using native PowerShell, send its hash to the custodian, manually transfer the package and verify at destination. The editable workbook and preparation records are outside the evidence manifest scope; retain them separately and document corrections. No timestamp authority or OpenSSL required.

The application never executes PowerShell, hashes evidence, accesses target websites or transfers evidence. Git metadata is descriptive, not proof of execution. Hash matching does not establish original authenticity or actual download provenance. Review and test before client use. See docs/VALIDATION.md.

## Excel template
Review `templates/Acquisition_Session_Record.xlsx` directly in Excel. The utility loads this file and populates only the explicitly mapped blank preparation cells in `app/workbook_builder.py`. The original template remains unchanged. Review layout changes together with the cell map and tests.
