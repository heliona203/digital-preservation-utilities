"""Discover released SOPs using numeric rather than lexicographic sorting."""
import re
from pathlib import Path

SOP_DIR = Path(__file__).resolve().parents[1] / "docs" / "SOP"
SOP_PATTERN = re.compile(r"SOP_v(\d+(?:\.\d+)*)\.md", re.IGNORECASE)

def highest_released_sop(directory=SOP_DIR):
    matches = []
    for file in Path(directory).glob("*.md"):
        match = SOP_PATTERN.fullmatch(file.name)
        if match:
            version = tuple(int(part) for part in match.group(1).split("."))
            matches.append((version, file))
    if not matches:
        raise FileNotFoundError(f"No released SOP_vN.N.md found in {directory}")
    parts, path = max(matches, key=lambda entry: (entry[0], entry[1].name))
    return ".".join(str(i) for i in parts), path
