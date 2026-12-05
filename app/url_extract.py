"""Extract and review target URLs from pasted research text. No network access."""
import html
import re
from urllib.parse import urlsplit
from app.package import validate_url

# An explicit scheme, www-prefix, or recognizable hostname with a suffix.
CANDIDATE = re.compile(
    r"""(?ix)(?<![\w@])(?:https?://|www\.|[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.(?:[a-z]{2,}|xn--[a-z0-9-]+))(?:[^\s<>"'\x60]*)"""
)
SUFFIX = ".,;:!?)}]>\u201d\u2019"
PREFIX = "([{<\u201c\u2018"

def extract_urls(text):
    """Ordered exact deduplication. Preserve query/path; do not follow redirects."""
    text = html.unescape(text or "")
    urls, seen = [], set()
    for match in CANDIDATE.finditer(text):
        # Do not reinterpret an unsupported URI scheme (ftp://, file://, etc.) as HTTPS.
        if text[max(0, match.start()-20):match.start()].endswith("://"):
            continue
        candidate = match.group(0).lstrip(PREFIX).rstrip(SUFFIX)
        if not re.match(r"(?i)^https?://", candidate):
            candidate = "https://" + candidate
        try:
            validate_url(candidate)
            host = urlsplit(candidate).hostname or ""
            if "." not in host or host.endswith("."):
                continue
        except ValueError:
            continue
        if candidate not in seen:
            urls.append(candidate)
            seen.add(candidate)
    return urls
