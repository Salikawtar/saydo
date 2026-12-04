"""
checks/code_check.py
Pure-Python rule-based scanner.  No AI, no Streamlit imports.

Public API
----------
run(files_dict) -> list[dict]
    files_dict: {filename: source_string, ...}
    Returns a list of findings, each:
        {"rule": str, "file": str, "line": int, "snippet": str}
"""

import re

# ---------------------------------------------------------------------------
# Personal-data field names (used by Rule 1 and Rule 3)
# ---------------------------------------------------------------------------
_PD_FIELDS = [
    "email", "name", "phone", "address", "dob", "date_of_birth",
    "ssn", "sin", "postcode", "zipcode", "income", "salary",
    "student_id",
]

# Pre-compiled pattern: whole-word match on any personal-data field name.
# \b ensures "filename" does not match "name" and "username" does not match.
_PD_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(f) for f in _PD_FIELDS) + r")\b",
    re.IGNORECASE,
)

# Write / insert indicators for Rule 2
_WRITE_PATTERNS = [
    re.compile(r"csv\.writer\b"),
    re.compile(r"\.writerow\("),
    re.compile(r"\.to_csv\("),
    re.compile(r'\bopen\([^)]*["\'][aw]["\']'),   # open(..., "w") or open(..., "a")
    re.compile(r"\bINSERT\s+INTO\b", re.IGNORECASE),
    re.compile(r"\bdb\.execute\b"),
]

# Delete / expiry indicators for Rule 2
_DELETE_PATTERNS = [
    re.compile(r"\bDELETE\b", re.IGNORECASE),
    re.compile(r"\.remove\("),
    re.compile(r"\bexpiry\b", re.IGNORECASE),
    re.compile(r"\bretention\b", re.IGNORECASE),
    re.compile(r"\bpurge\b", re.IGNORECASE),
]

# Log-call prefixes for Rule 3
_LOG_PATTERN = re.compile(r"\b(print|logging\.[a-z]+|logger\.[a-z]+)\s*\(")

# Secret variable-name pattern for Rule 4
_SECRET_VAR_PATTERN = re.compile(
    r"\b[a-zA-Z_][a-zA-Z0-9_]*\b",
)
_SECRET_NAME_PATTERN = re.compile(
    r"\b(?:[a-zA-Z_][a-zA-Z0-9_]*)?\b(api_key|password|secret|token|private_key)\b",
    re.IGNORECASE,
)
# Assignment of a non-empty string literal: varname = "..." or varname = '...'
# Matches both prefixed names (OPENAI_API_KEY = "...") and bare names (password = "...").
_SECRET_ASSIGN_PATTERN = re.compile(
    r"""(?i)\b(?:[a-zA-Z_]\w*?)?(api_key|password|secret|token|private_key)[a-zA-Z0-9_]*"""
    r"""\s*=\s*(?P<q>["'])(?P<val>.+?)(?P=q)""",
)

# Patterns that suggest an automated decision (Rule 5)
_DECISION_CALL_PATTERN = re.compile(r"\b(predict|classify|score)\s*\(")
# Match only when a decision word is assigned (=) or returned.
# Requiring `=\s*` or `return\s+` before the quote avoids false positives
# on column-name lists like writerow([..."eligible"...]).
# The word boundary after the stem (\w*) catches "approved", "rejected", etc.
_DECISION_ASSIGN_PATTERN = re.compile(
    r"""(?:=\s*|\breturn\s+)(["'])(?:approve|reject|eligible|denied)\w*\1""",
    re.IGNORECASE,
)

# Human-review keywords for Rule 5 context window check
_REVIEW_PATTERN = re.compile(
    r"\b(review|human|manual|caseworker|override|appeal)\b", re.IGNORECASE
)

# Patterns for external-service calls (Rule 6)
_EXTERNAL_PATTERN = re.compile(
    r"\b(requests\.|httpx\.|urllib[.\s]|aiohttp\.|openai\.|anthropic\.|"
    r"google\.generativeai)\b"
)
_LOCAL_PATTERN = re.compile(r"(localhost|127\.0\.0\.1)")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_comment_line(line: str) -> bool:
    """Return True if the stripped line starts with '#'."""
    return line.lstrip().startswith("#")


def _strip_inline_comment(line: str) -> str:
    """Remove a trailing inline # comment (naive but good enough for rule scanning)."""
    # Only strip if '#' appears after some non-string content.
    # Simple approach: split on first '#' that isn't inside a string.
    result = []
    in_str = None
    for ch in line:
        if in_str:
            if ch == in_str:
                in_str = None
        else:
            if ch in ('"', "'"):
                in_str = ch
            elif ch == "#":
                break
        result.append(ch)
    return "".join(result)


# ---------------------------------------------------------------------------
# Individual rules
# ---------------------------------------------------------------------------

def _rule1_personal_data(filename: str, lines: list[str]) -> list[dict]:
    """Rule 1: one finding per file listing all personal-data field names found,
    with the first line number where any of them appears."""
    # Match: varname = ... OR "fieldname": ... OR fieldname=... (kwarg)
    assign_pattern = re.compile(
        r"""(?i)\b(""" + "|".join(re.escape(f) for f in _PD_FIELDS) + r""")\b\s*[:=]""",
    )
    first_line: int | None = None
    fields_seen: list[str] = []
    seen_set: set[str] = set()
    for i, raw in enumerate(lines, 1):
        if _is_comment_line(raw):
            continue
        line = _strip_inline_comment(raw)
        for m in assign_pattern.finditer(line):
            field = m.group(1).lower()
            if field not in seen_set:
                seen_set.add(field)
                fields_seen.append(field)
            if first_line is None:
                first_line = i
    if not fields_seen:
        return []
    snippet = "Personal-data fields collected: " + ", ".join(fields_seen)
    return [{"rule": "R1", "file": filename, "line": first_line, "snippet": snippet}]


def _rule2_no_deletion(filename: str, lines: list[str]) -> list[dict]:
    """Rule 2: file writes with no delete/expiry anywhere in the same file."""
    full_text = "\n".join(lines)
    has_write = any(p.search(full_text) for p in _WRITE_PATTERNS)
    has_delete = any(p.search(full_text) for p in _DELETE_PATTERNS)
    if not has_write or has_delete:
        return []
    # Report the first write line
    for i, raw in enumerate(lines, 1):
        if _is_comment_line(raw):
            continue
        line = _strip_inline_comment(raw)
        if any(p.search(line) for p in _WRITE_PATTERNS):
            return [{"rule": "R2", "file": filename,
                     "line": i, "snippet": raw.rstrip()}]
    return []


def _rule3_data_in_logs(filename: str, lines: list[str]) -> list[dict]:
    """Rule 3: log/print calls whose argument region contains a personal-data keyword."""
    findings = []
    for i, raw in enumerate(lines, 1):
        if _is_comment_line(raw):
            continue
        line = _strip_inline_comment(raw)
        if _LOG_PATTERN.search(line) and _PD_PATTERN.search(line):
            findings.append({"rule": "R3", "file": filename,
                              "line": i, "snippet": raw.rstrip()})
    return findings


def _rule4_secrets(filename: str, lines: list[str]) -> list[dict]:
    """Rule 4: variable name containing api_key/password/secret/token/private_key
    assigned a non-empty string literal."""
    findings = []
    for i, raw in enumerate(lines, 1):
        if _is_comment_line(raw):
            continue
        line = _strip_inline_comment(raw)
        if _SECRET_ASSIGN_PATTERN.search(line):
            m = _SECRET_ASSIGN_PATTERN.search(line)
            if m and m.group("val"):  # non-empty string
                findings.append({"rule": "R4", "file": filename,
                                  "line": i, "snippet": raw.rstrip()})
    return findings


def _rule5_auto_decision(filename: str, lines: list[str]) -> list[dict]:
    """Rule 5: automated decision (predict/classify/score or approve/reject/eligible/denied)
    with no human-review keyword within 10 lines above or below."""
    findings = []
    for i, raw in enumerate(lines, 1):
        if _is_comment_line(raw):
            continue
        line = _strip_inline_comment(raw)
        is_decision = (
            _DECISION_CALL_PATTERN.search(line)
            or _DECISION_ASSIGN_PATTERN.search(line)
        )
        if not is_decision:
            continue
        # Check ±10 lines for human-review keywords
        window_start = max(0, i - 1 - 10)
        window_end = min(len(lines), i + 10)
        context = "\n".join(lines[window_start:window_end])
        if not _REVIEW_PATTERN.search(context):
            findings.append({"rule": "R5", "file": filename,
                              "line": i, "snippet": raw.rstrip()})
    return findings


def _rule6_external_services(filename: str, lines: list[str]) -> list[dict]:
    """Rule 6: calls to external HTTP/AI libraries not restricted to localhost."""
    findings = []
    for i, raw in enumerate(lines, 1):
        if _is_comment_line(raw):
            continue
        line = _strip_inline_comment(raw)
        if _EXTERNAL_PATTERN.search(line) and not _LOCAL_PATTERN.search(line):
            findings.append({"rule": "R6", "file": filename,
                              "line": i, "snippet": raw.rstrip()})
    return findings


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

RULES = [
    _rule1_personal_data,
    _rule2_no_deletion,
    _rule3_data_in_logs,
    _rule4_secrets,
    _rule5_auto_decision,
    _rule6_external_services,
]


def run(files_dict: dict[str, str]) -> list[dict]:
    """Scan all files against all 6 rules.

    Parameters
    ----------
    files_dict : {filename: source_string}

    Returns
    -------
    list of findings, each: {rule, file, line, snippet}
    """
    findings = []
    for filename, source in files_dict.items():
        lines = source.splitlines()
        for rule_fn in RULES:
            findings.extend(rule_fn(filename, lines))
    return findings
