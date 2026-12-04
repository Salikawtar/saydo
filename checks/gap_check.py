"""
checks/gap_check.py
AI-powered "Say vs Do" gap analysis.

Exposes:
    run(claims, findings, form_answers) -> dict
        Sends the policy claims (from policy_check) and the code findings
        (from code_check) to the AI in a single call.
        Returns:
        {
            "gaps": [
                {
                    "claim":         str,   # concise restatement of the policy claim
                    "claim_quote":   str,   # verbatim quote from the description
                    "topic":         str,   # 2-4 word label, e.g. "API key exposure"
                    "finding_rule":  str,   # e.g. "R4"
                    "file":          str,   # filename where the finding was detected
                    "line":          int,   # line number of the finding
                    "explanation":   str,   # one plain-language sentence
                    "suggested_fix": str,   # actionable fix
                    "framework_ref": str,   # Canada AIA or NIST AI RMF item
                }
            ],
            "finding_notes": [
                {
                    "rule":          str,
                    "file":          str,
                    "line":          int,
                    "explanation":   str,
                    "suggested_fix": str,
                    "framework_ref": str,
                }
            ],
        }
        On unrecoverable parse failure, both lists are empty and the dict
        contains an "error" key with a plain-English message.
"""

import json

from utils.ai_adapter import ask

_FRAMEWORK_REFS = {
    "R1": "NIST AI RMF: MAP (data and privacy risks) | Privacy Act: collect only what is needed",
    "R2": "NIST AI RMF: MANAGE (data retention) | Privacy Act: retention and disposal",
    "R3": "NIST AI RMF: MANAGE (protect personal data) | Privacy Act: safeguards",
    "R4": "NIST AI RMF: MANAGE (security and resilience)",
    "R5": "NIST AI RMF: GOVERN (human oversight) | Directive on Automated Decision-Making: human intervention",
    "R6": "NIST AI RMF: MAP (third-party risks) | Privacy Act: disclosure to third parties",
}

_SYSTEM_PROMPT = """\
You are an expert responsible-AI auditor specialising in "Say vs Do" gap analysis.
You compare policy claims made in a project description with concrete code evidence
from an automated code scan, and explain every mismatch in plain language.
You always reply with valid JSON only - no markdown fences, no commentary.
"""


def _build_user_prompt(claims: list, findings: list, form_answers: dict) -> str:
    """Compose the prompt for a single AI call covering both gaps and finding notes."""
    claims_json = json.dumps(claims, indent=2)
    findings_json = json.dumps(findings, indent=2)

    form_lines = []
    for key, label in {
        "tool_name": "Tool name",
        "purpose": "Purpose",
        "who_affected": "Who is affected",
        "personal_data_collected": "Personal data collected",
        "makes_automated_decisions": "Makes automated decisions",
        "human_review": "Human review step",
        "data_retention": "Data retention policy",
        "ai_model_vendor": "AI model / vendor",
    }.items():
        val = form_answers.get(key, "")
        if val:
            form_lines.append(f"- {label}: {val}")
    form_summary = "\n".join(form_lines) if form_lines else "(none provided)"

    return f"""\
You are auditing an AI project.  Below are three inputs.

--- FORM ANSWERS ---
{form_summary}

--- POLICY CLAIMS ---
These are explicit responsible-AI claims extracted from the project description.
Each claim has: "claim" (concise restatement), "area", "source" (verbatim quote).
{claims_json}

--- CODE FINDINGS ---
These are concrete issues found by an automated code scanner.
Each finding has: "rule", "file", "line", "snippet".
Rule codes: R1=personal data collected, R2=data stored with no deletion,
R3=personal data in logs, R4=secrets in code, R5=automated decision/no human review,
R6=data sent to external service.
{findings_json}

--- TASK ---
Produce a JSON object with exactly two keys: "gaps" and "finding_notes".

1. "gaps"
   List every case where a policy claim is CONTRADICTED by a code finding.
   Only list a gap when the code finding is direct evidence against the claim.
   For each gap provide ALL of:
     - "claim":         the concise claim text (copy from POLICY CLAIMS above)
     - "claim_quote":   the exact verbatim source quote (copy from POLICY CLAIMS "source")
     - "topic":         2 to 4 words naming the specific issue (e.g. "API key exposure",
                        "90-day deletion", "income threshold rule") -- no em dashes
     - "finding_rule":  the rule code (e.g. "R4") from CODE FINDINGS
     - "file":          the filename from that finding (copy exactly)
     - "line":          the line number from that finding (integer, copy exactly)
     - "explanation":   ONE plain-language sentence explaining why this is a gap
     - "suggested_fix": a short, actionable fix the team can apply

2. "finding_notes"
   For EVERY finding in CODE FINDINGS (whether or not it caused a gap) provide:
     - "rule":          the rule code (copy exactly)
     - "file":          the filename (copy exactly)
     - "line":          the line number (integer, copy exactly)
     - "explanation":   ONE plain-language sentence describing the problem
     - "suggested_fix": a short, actionable fix

Return ONLY a JSON object - no markdown fences, no extra keys, no commentary:
{{
  "gaps": [
    {{
      "claim": "...", "claim_quote": "...", "topic": "...", "finding_rule": "...",
      "file": "...", "line": 0,
      "explanation": "...", "suggested_fix": "..."
    }}
  ],
  "finding_notes": [
    {{
      "rule": "...", "file": "...", "line": 0,
      "explanation": "...", "suggested_fix": "..."
    }}
  ]
}}
"""


def _parse_response(raw: str) -> dict:
    """Parse the AI's raw string as JSON and validate its top-level shape."""
    text = raw.strip()
    if text.startswith("```"):
        inner = []
        for line in text.splitlines()[1:]:
            if line.strip().startswith("```"):
                break
            inner.append(line)
        text = "\n".join(inner)

    data = json.loads(text)

    if "gaps" not in data or "finding_notes" not in data:
        raise ValueError("Response JSON missing 'gaps' or 'finding_notes' key.")

    return data


def _apply_framework_refs(data: dict, findings: list) -> dict:
    """
    Post-process the parsed AI response:
    1. Convert 'line' to int in all gaps and finding_notes.
    2. Drop gaps whose (finding_rule, line) do not match a real finding
       (hallucination guard).
    3. Drop finding_notes whose (rule, line) do not match a real finding.
    4. Set framework_ref from the fixed lookup table on all retained items.
    """
    real = {(f["rule"], int(f["line"])) for f in findings}

    cleaned_gaps = []
    for g in data.get("gaps", []):
        try:
            line = int(g.get("line", 0))
        except (TypeError, ValueError):
            continue
        rule = g.get("finding_rule", "")
        if (rule, line) not in real:
            continue
        g["line"] = line
        g["framework_ref"] = _FRAMEWORK_REFS.get(rule, "")
        # Ensure topic is present (guard against model omitting it)
        if not g.get("topic"):
            g["topic"] = ""
        cleaned_gaps.append(g)

    cleaned_notes = []
    for n in data.get("finding_notes", []):
        try:
            line = int(n.get("line", 0))
        except (TypeError, ValueError):
            continue
        rule = n.get("rule", "")
        if (rule, line) not in real:
            continue
        n["line"] = line
        n["framework_ref"] = _FRAMEWORK_REFS.get(rule, "")
        cleaned_notes.append(n)

    data["gaps"] = cleaned_gaps
    data["finding_notes"] = cleaned_notes
    return data


def _empty_error_result(reason: str) -> dict:
    """Return a well-shaped result that signals a parse failure."""
    return {
        "gaps": [],
        "finding_notes": [],
        "error": reason,
    }


def run(claims: list, findings: list, form_answers: dict | None = None) -> dict:
    """
    Identify "Say vs Do" gaps between policy claims and code findings.

    Args:
        claims:       List of claim dicts from policy_check.run().
        findings:     List of finding dicts from code_check.run().
        form_answers: Optional dict of project-form field values.

    Returns:
        A dict with keys "gaps" and "finding_notes".
        On failure also contains an "error" key; both lists will be empty.
    """
    if form_answers is None:
        form_answers = {}

    if not claims and not findings:
        return {"gaps": [], "finding_notes": []}

    user_prompt = _build_user_prompt(claims, findings, form_answers)

    # Gap check responses can be large (gaps + enriched notes for every finding),
    # so request more tokens than the default 2048.
    _MAX_TOKENS = 4096

    # First attempt
    try:
        raw = ask(_SYSTEM_PROMPT, user_prompt, max_tokens=_MAX_TOKENS)
        data = _parse_response(raw)
        return _apply_framework_refs(data, findings)
    except (json.JSONDecodeError, ValueError):
        pass  # fall through to retry
    except RuntimeError as exc:
        return _empty_error_result(str(exc))

    # Retry once with an explicit nudge
    retry_prompt = (
        user_prompt
        + "\n\nIMPORTANT: Your previous response could not be parsed as JSON. "
        "Return ONLY the raw JSON object - no markdown, no extra text."
    )
    try:
        raw = ask(_SYSTEM_PROMPT, retry_prompt, max_tokens=_MAX_TOKENS)
        data = _parse_response(raw)
        return _apply_framework_refs(data, findings)
    except (json.JSONDecodeError, ValueError) as exc:
        return _empty_error_result(
            f"Could not parse AI response after two attempts: {exc}"
        )
    except RuntimeError as exc:
        return _empty_error_result(str(exc))
