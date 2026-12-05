# Validation before client use

Have an independent reviewer approve the actual PowerShell command content at the commit used to generate Outlook instructions. Test with dummy files on Windows and preserve the results.

- Compare email content to the actual reviewed command templates, including headings and complete command bodies; verify correct ZIP filename, hash, case and SOP.
- ZIP hash verification: match/mismatch/invalid hash/missing ZIP; spaces and apostrophes in path; repeated attempts without log overwrite; saved PASS/FAIL.
- Routine Defender scan and manual File Explorer review of extracted administrative files and empty evidence folders. No scripted ZIP inventory whitelist required.
- Automatic environment reporting: Windows, PowerShell, network, installed Chrome/OBS/Wireshark/Excel, Hunchly/Npcap where detectable. Verify source paths and correct NOT DETECTED for unsupported layouts.
- Session clock logs: S/E, Start/End, mixed case, whitespace, invalid inputs with re-prompt, recorded local/UTC timestamps, multiple sessions without overwrite, failed w32tm commands, disconnected NIST time server and actual exit code reporting. Log existence is not proof that synchronization succeeded.
- Confirm the standalone acquisition-time command is absent from generated emails and the clock command does not open or modify Excel; session times are entered manually.
- Final manifest: final workbook and 00_Preparation included; pre-manifest verification and clock logs included; hidden files discovered; reparse points blocked; repeated generation fails rather than overwrites; note that post-manifest logs are outside the initial sealed snapshot.
- Destination verification: matching contents, changed/missing/extra files, altered manifest or bad custodian hash; saved PASS/FAIL.

Keep Protected View enabled for transferred Office files and do not enable executable or external content. Record environment-specific limitations and results. This does not constitute forensic certification or a legal admissibility determination.
