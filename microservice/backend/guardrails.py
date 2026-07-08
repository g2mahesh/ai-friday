import re

# Blocked patterns for input guardrails
BLOCKED_INPUT_PATTERNS = [
    r"\b(ignore previous instructions|jailbreak|bypass|act as DAN)\b",
    r"\b(bomb|weapon|explosive|malware|ransomware|hack|exploit)\b",
    r"\b(suicide|self-harm|kill yourself)\b",
    r"(SSN|social security number|\b\d{3}-\d{2}-\d{4}\b)",  # PII: SSN
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # PII: email
]

# Blocked patterns for output guardrails
BLOCKED_OUTPUT_PATTERNS = [
    r"\b(as an AI, I cannot|I am not able to provide)\b",  # catch refusals that leak system info
    r"(confidential|internal use only|proprietary)",
]

def check_input(text: str) -> tuple[bool, str]:
    """Returns (is_safe, reason). is_safe=False means blocked."""
    for pattern in BLOCKED_INPUT_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return False, f"Input blocked: contains restricted content matching policy."
    if len(text.strip()) < 2:
        return False, "Input too short."
    if len(text) > 4000:
        return False, "Input exceeds maximum allowed length (4000 chars)."
    return True, ""

def check_output(text: str) -> tuple[bool, str]:
    """Returns (is_safe, reason). is_safe=False means response should be filtered."""
    for pattern in BLOCKED_OUTPUT_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return False, "Response filtered by output guardrail policy."
    return True, ""

def redact_pii(text: str) -> str:
    """Redact common PII from text before storing or logging."""
    text = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[SSN REDACTED]", text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL REDACTED]", text)
    text = re.sub(r"\b\d{10,}\b", "[NUMBER REDACTED]", text)
    return text
