"""Format manual transfer instructions; never execute or calculate a hash."""
import re
from pathlib import Path
from zipfile import ZipFile

def normalize_hash(value):
    value = value.strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError("Paste exactly 64 hexadecimal characters from PowerShell.")
    return value.upper()

def hash_command(path):
    quoted = str(Path(path).resolve()).replace("'", "''")
    return f"(Get-FileHash -Algorithm SHA256 -LiteralPath '{quoted}' -ErrorAction Stop).Hash"

def package_sop(path):
    with ZipFile(path) as archive:
        names = [n for n in archive.namelist()
                 if re.fullmatch(r"00_Preparation/SOP_v\d+(?:\.\d+)*\.md", n)]
    if len(names) != 1:
        raise ValueError("Expected exactly one packaged SOP")
    return names[0].split("SOP_v", 1)[1][:-3]

def reference_email(case, name, number, url, investigator, package, sop, digest):
    digest = normalize_hash(digest)
    return "\n".join([
        f"Subject: Digital Preservation | Preparation Package | Case {case} | Acquisition {number:03d}",
        "", f"Case Number: {case}", f"Case Name: {name}",
        f"Intended case folder: {case} - {name}",
        f"Acquisition ID: {number:03d}", f"Target URL: {url}",
        f"Investigator: {investigator}", f"SOP Version: {sop}",
        "", f"Preparation Package: {Path(package).name}", f"SHA-256: {digest}",
        "", "Reference hash supplied by the operator for the administrative ZIP.",
        "Independently verify the downloaded ZIP against this reference before extraction.",
        "The intended case folder is an organizational label, not a hashed artifact."
    ])
