"""
checks/policy_check.py
AI-powered analysis of the project description / privacy notice.

Exposes:
    run(description_text, form_answers) -> dict
        Sends the project description and key form answers to the AI.
        Returns:
        {
            "claims": [
                {
                    "claim":  str,   # explicit claim made in the text
                    "area":   str,   # one of privacy/fairness/transparency/accountability/security
                    "source": str,   # exact verbatim quote from the description
                }
            ],
            "area_scores": {
                "privacy":        {"color": "green"|"amber"|"red", "reason": str},
                "fairness":       {"color": ..., "reason": str},
                "transparency":   {"color": ..., "reason": str},
                "accountability": {"color": ..., "reason": str},
                "security":       {"color": ..., "reason": str},
            }
        }
        On unrecoverable parse failure the claims list is empty and each
        area_score carries color "amber" with an error reason.
"""

import json

from utils.ai_adapter import ask

_AREAS = ["privacy", "fairness", "transparency", "accountability", "security"]

_SYSTEM_PROMPT = """\
You are an expert responsible-AI auditor.
You analyse project descriptions and privacy notices to identify what
claims a team is making about how they handle data and AI responsibly.
You always reply with valid JSON only - no markdown fences, no commentary.
"""


def _build_user_prompt(description_text: str, form_answers: dict) -> str:
    """Compose the prompt that asks the AI for claims + area scores."""
    form_summary_lines = []
    field_labels = {
        "tool_name": "Tool name",
        "purpose": "Purpose",
        "who_affected": "Who is affected",
        "personal_data_collected": "Personal data collected",
        "makes_automated_decisions": "Makes automated decisions",
        "human_review": "Human review step",
        "data_retention": "Data retention policy",
        "ai_model_vendor": "AI model / vendor",
    }
    for key, label in field_labels.items():
        value = form_answers.get(key, "")
        if value:
            form_summary_lines.append(f"- {label}: {value}")
    form_summary = "\n".join(form_summary_lines)

    return f"""\
Below is a project description / privacy notice, plus the team's answers to a
short responsible-AI form. Analyse the description text carefully.

--- FORM ANSWERS ---
{form_summary}

--- DESCRIPTION TEXT ---
{description_text}

--- TASK ---
1. Extract every explicit claim the team makes about responsible AI.
   For each claim identify:
     - "claim":  a concise restatement in your own words
     - "area":   the most relevant area (choose exactly one of:
                 privacy, fairness, transparency, accountability, security)
     - "source": the exact verbatim quote from the description that supports
                 this claim (copy it word-for-word)

2. Rate each of the five areas (privacy, fairness, transparency,
   accountability, security) as "green", "amber", or "red":
     - green  = the description makes a clear, credible commitment
     - amber  = partial or vague commitment, or only implied
     - red    = no meaningful commitment, or a clear gap

   For each area provide a one-sentence "reason" explaining the rating.

Return ONLY a JSON object with this exact shape (no extra keys, no markdown):
{{
  "claims": [
    {{"claim": "...", "area": "...", "source": "..."}}
  ],
  "area_scores": {{
    "privacy":        {{"color": "green"|"amber"|"red", "reason": "..."}},
    "fairness":       {{"color": "green"|"amber"|"red", "reason": "..."}},
    "transparency":   {{"color": "green"|"amber"|"red", "reason": "..."}},
    "accountability": {{"color": "green"|"amber"|"red", "reason": "..."}},
    "security":       {{"color": "green"|"amber"|"red", "reason": "..."}}
  }}
}}
"""


def _empty_error_result(reason: str) -> dict:
    """Return a well-shaped result that signals a parse failure."""
    return {
        "claims": [],
        "area_scores": {
            area: {
                "color": "grey",
                "reason": "Not assessed: the AI response could not be read. Please run the check again.",
            }
            for area in _AREAS
        },
    }


def _parse_response(raw: str) -> dict:
    """
    Parse the AI's raw string as JSON and validate its top-level shape.

    Returns the parsed dict, or raises ValueError if parsing fails or the
    required keys are absent.
    """
    # Strip accidental markdown fences the model may have added
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        # Drop the opening fence line and any trailing fence
        inner = []
        for line in lines[1:]:
            if line.strip().startswith("```"):
                break
            inner.append(line)
        text = "\n".join(inner)

    data = json.loads(text)

    if "claims" not in data or "area_scores" not in data:
        raise ValueError("Response JSON missing 'claims' or 'area_scores' key.")

    for area in _AREAS:
        if area not in data["area_scores"]:
            raise ValueError(f"area_scores missing key: {area}")

    return data


def run(description_text: str, form_answers: dict | None = None) -> dict:
    """
    Analyse the project description and return a structured policy result.

    Args:
        description_text: The free-text project description / privacy notice.
        form_answers:     Dict of project-form field values (optional but
                          recommended; improves context for the AI).

    Returns:
        A dict with keys "claims" (list) and "area_scores" (dict).
    """
    if form_answers is None:
        form_answers = {}

    user_prompt = _build_user_prompt(description_text, form_answers)

    # First attempt
    try:
        raw = ask(_SYSTEM_PROMPT, user_prompt)
        return _parse_response(raw)
    except (json.JSONDecodeError, ValueError):
        pass  # fall through to retry

    # Retry once with an explicit nudge
    retry_prompt = (
        user_prompt
        + "\n\nIMPORTANT: Your previous response could not be parsed as JSON. "
        "Return ONLY the raw JSON object - no markdown, no extra text."
    )
    try:
        raw = ask(_SYSTEM_PROMPT, retry_prompt)
        return _parse_response(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        return _empty_error_result(
            f"Could not parse AI response after two attempts: {exc}"
        )
    except RuntimeError as exc:
        return _empty_error_result(str(exc))
