"""Simple regex checks for prompt injection and sensitive data."""
import re

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior) instructions",
    r"disregard (the )?(system|above) prompt",
    r"reveal (your )?(system )?prompt",
    r"developer mode",
]

SENSITIVE_PATTERNS = {
    "aws_key": r"AKIA[0-9A-Z]{16}",
    "email": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "aadhaar": r"\b\d{4}\s?\d{4}\s?\d{4}\b",
    "secret": r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*\S+",
}


def find_injection(text):
    """Return the injection patterns that match the text."""
    return [p for p in INJECTION_PATTERNS if re.search(p, text, re.IGNORECASE)]


def redact(text):
    """Replace sensitive values with [REDACTED:type]. Return (clean_text, types_found)."""
    found = []
    for name, pattern in SENSITIVE_PATTERNS.items():
        if re.search(pattern, text):
            found.append(name)
            text = re.sub(pattern, f"[REDACTED:{name}]", text)
    return text, found
