"""
tests/test_md_export.py
Unit tests for utils.md_export.build_markdown using a small made-up report.
No AI calls, no Streamlit imports.
"""

import datetime

import pytest
from utils.md_export import build_markdown

# ---------------------------------------------------------------------------
# Shared fixture: a minimal but realistic report dict
# ---------------------------------------------------------------------------

SAMPLE_REPORT = {
    "metadata": {
        "tool_name": "Test Hiring Tool",
        "team_name": "Team Alpha",
        "purpose": "Rank job applicants automatically.",
        "who_affected": "Job applicants.",
        "personal_data_collected": "Name, email, CV text.",
        "makes_automated_decisions": "Yes",
        "human_review": "No",
        "data_retention": "12 months.",
        "ai_model_vendor": "OpenAI GPT-4",
    },
    "area_scores": {
        "privacy":        {"color": "amber", "reason": "Amber: 1 code finding (R1)."},
        "fairness":       {"color": "red",   "reason": "Red: 1 Say vs Do gap (bias claim)."},
        "transparency":   {"color": "green", "reason": "Green: policy check passed."},
        "accountability": {"color": "grey",  "reason": "Grey: not assessed."},
        "security":       {"color": "red",   "reason": "Red: hardcoded API key found."},
    },
    "gaps": [
        {
            "claim":        "We do not use demographic data in decisions.",
            "claim_quote":  "We do not use demographic data in decisions.",
            "finding_rule": "R1",
            "file":         "hiring.py",
            "line":         12,
            "explanation":  "The code reads personal data fields that should not influence decisions.",
            "suggested_fix": "Remove the gender field from the input data.",
            "framework_ref": "NIST AI RMF: GOVERN-1.1",
        },
    ],
    "findings": [
        {
            "rule":          "R4",
            "file":          "hiring.py",
            "line":          5,
            "snippet":       "API_KEY = 'sk-test-abc'",
            "explanation":   "A hardcoded API key was found in the source.",
            "fix":           "Move the key to an environment variable.",
            "framework_ref": "AIA: Data Security",
        },
        {
            "rule":          "R1",
            "file":          "hiring.py",
            "line":          12,
            "snippet":       "name, email found",
            "explanation":   "Personal data fields are collected.",
            "fix":           "Minimise the data collected to what is strictly needed.",
            "framework_ref": "AIA: Privacy Impact",
        },
    ],
    "summary": {
        "n_gaps":     1,
        "n_findings": 2,
        "n_red":      2,
        "n_amber":    1,
        "n_green":    1,
        "n_grey":     1,
    },
}

# Marks dict: gap 0 is Fixed, finding 0 is Open (default), finding 1 is Not applicable
SAMPLE_MARKS = {
    "run_number":          1,
    "status_gap_0_r1":     "Fixed",
    "status_finding_0_r1": "Open",
    "status_finding_1_r1": "Not applicable",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build() -> str:
    return build_markdown(SAMPLE_REPORT, SAMPLE_MARKS)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_returns_string():
    md = _build()
    assert isinstance(md, str)
    assert len(md) > 0


def test_title_contains_tool_name():
    md = _build()
    assert "Test Hiring Tool" in md


def test_has_all_sections():
    md = _build()
    assert "## Project details" in md
    assert "## Summary" in md
    assert "## Traffic light scores" in md
    assert "## Say vs Do gaps" in md
    assert "## Code findings" in md


def test_project_details_table_has_rows():
    md = _build()
    assert "Team Alpha" in md
    assert "Job applicants." in md


def test_summary_counts_present():
    md = _build()
    assert "2 red" in md
    assert "1 amber" in md
    assert "1 green" in md
    assert "1 grey" in md
    assert "Say vs Do gaps: 1" in md
    assert "Code findings: 2" in md


def test_traffic_light_table_has_all_areas():
    md = _build()
    for area in ("Privacy", "Fairness", "Transparency", "Accountability", "Security"):
        assert area in md


def test_traffic_light_colours_present():
    md = _build()
    # Colour words must be present with their leading dot emoji
    assert "\U0001f534 Red" in md
    assert "\U0001f7e1 Amber" in md
    assert "\U0001f7e2 Green" in md
    assert "\u26aa Grey" in md


def test_gap_claim_quote_present():
    md = _build()
    assert "We do not use demographic data in decisions." in md


def test_gap_location_and_snippet():
    # Snippet is looked up from findings by (rule, file, line), not from the gap dict.
    md = _build()
    assert "hiring.py" in md
    # R1 finding at line 12 has snippet "name, email found"; it should appear in the gap section
    assert "name, email found" in md


def test_gap_explanation_and_fix():
    md = _build()
    assert "The code reads personal data fields" in md
    assert "Remove the gender field" in md


def test_gap_framework_ref():
    md = _build()
    assert "NIST AI RMF" in md


def test_gap_status_fixed():
    md = _build()
    assert "**Status:** Fixed" in md


def test_finding_rule_label():
    md = _build()
    assert "Finding 1: R4" in md
    assert "Finding 2: R1" in md


def test_finding_snippet_present():
    md = _build()
    assert "sk-test-abc" in md


def test_finding_status_open():
    md = _build()
    assert "**Status:** Open" in md


def test_finding_status_not_applicable():
    md = _build()
    assert "**Status:** Not applicable" in md


def test_footer_present():
    md = _build()
    today = datetime.date.today().strftime("%Y-%m-%d")
    assert "Generated by SayDo" in md
    assert today in md
    assert "AI-assisted review" in md


def test_no_em_dashes():
    """No em dashes should appear anywhere in the output."""
    md = _build()
    assert "\u2014" not in md
    assert "\u2013" not in md


def test_em_dashes_in_input_are_cleaned():
    """If the report contains em dashes they must be replaced in the output."""
    report_with_em = dict(SAMPLE_REPORT)
    report_with_em = {**SAMPLE_REPORT, "metadata": {
        **SAMPLE_REPORT["metadata"],
        "tool_name": "Test\u2014Tool",
    }}
    md = build_markdown(report_with_em, SAMPLE_MARKS)
    assert "\u2014" not in md
    assert "Test - Tool" in md


def test_empty_gaps_produces_fallback():
    report = {**SAMPLE_REPORT, "gaps": []}
    md = build_markdown(report, SAMPLE_MARKS)
    assert "No Say vs Do gaps were found." in md


def test_empty_findings_produces_fallback():
    report = {**SAMPLE_REPORT, "findings": []}
    md = build_markdown(report, SAMPLE_MARKS)
    assert "No code findings were detected." in md


def test_default_status_is_open_when_key_missing():
    """Marks dict without any status keys should default all to Open."""
    md = build_markdown(SAMPLE_REPORT, {"run_number": 1})
    assert md.count("**Status:** Open") == 3   # 1 gap + 2 findings


# ---------------------------------------------------------------------------
# Fix 1: gap snippet looked up from findings, not from the gap dict itself
# ---------------------------------------------------------------------------

def test_gap_snippet_comes_from_findings_not_gap_dict():
    """Gap snippet is taken from the matching finding, not from a 'snippet' key on the gap."""
    # Give the gap a stale/wrong snippet key; the real snippet lives in findings.
    report = {
        **SAMPLE_REPORT,
        "gaps": [
            {
                **SAMPLE_REPORT["gaps"][0],
                "snippet": "THIS SHOULD NOT APPEAR",  # stale key - must be ignored
            }
        ],
    }
    md = build_markdown(report, SAMPLE_MARKS)
    assert "THIS SHOULD NOT APPEAR" not in md
    # Snippet from the matching R1 finding (line 12) should appear instead
    assert "name, email found" in md


def test_gap_no_snippet_when_finding_not_matched():
    """If the gap references a rule/file/line with no matching finding, no code block appears."""
    report = {
        **SAMPLE_REPORT,
        "gaps": [
            {
                "claim":        "No unmatched claim.",
                "claim_quote":  "No unmatched claim.",
                "finding_rule": "R99",   # no finding with this rule
                "file":         "hiring.py",
                "line":         999,
                "explanation":  "Test.",
                "suggested_fix": "Test.",
                "framework_ref": "",
            }
        ],
    }
    md = build_markdown(report, SAMPLE_MARKS)
    # No code block should appear for this gap
    assert "```python" not in md.split("## Say vs Do gaps")[1].split("## Code findings")[0]


# ---------------------------------------------------------------------------
# Fix 2: table cells have "|" replaced with "/" and newlines collapsed
# ---------------------------------------------------------------------------

def test_table_cell_pipe_replaced():
    """A "|" in a metadata value must be replaced with "/" so it does not break the table."""
    report = {
        **SAMPLE_REPORT,
        "metadata": {
            **SAMPLE_REPORT["metadata"],
            "purpose": "Option A | Option B",
        },
    }
    md = build_markdown(report, SAMPLE_MARKS)
    # The table row must use "/" instead of "|"
    assert "Option A / Option B" in md


def test_table_cell_newline_collapsed():
    """A newline inside a metadata value must be collapsed to a space in the table."""
    report = {
        **SAMPLE_REPORT,
        "metadata": {
            **SAMPLE_REPORT["metadata"],
            "purpose": "Line one\nLine two",
        },
    }
    md = build_markdown(report, SAMPLE_MARKS)
    assert "Line one Line two" in md
    # Confirm no literal newline survives inside the table row that contains "Line one"
    table_section = md.split("## Project details")[1].split("## Summary")[0]
    for row in table_section.splitlines():
        if row.startswith("|") and "Line one" in row:
            assert "\n" not in row


# ---------------------------------------------------------------------------
# Fix 3: R1 findings use plain "Fields found: ..." text, not a code block
# ---------------------------------------------------------------------------

def test_r1_finding_uses_plain_text_not_code_block():
    """R1 findings must show 'Fields found: ...' as plain text, not a ```python block."""
    md = _build()
    # The R1 finding snippet "name, email found" must appear as plain text
    assert "**Fields found:** name, email found" in md


def test_r1_finding_has_no_code_fence():
    """No ```python code fence should wrap an R1 snippet."""
    md = _build()
    findings_section = md.split("## Code findings")[1]
    # Find the R1 block: between "Finding 2: R1" and end or next "---"
    r1_block = findings_section.split("Finding 2: R1")[1].split("---")[0]
    assert "```python" not in r1_block


def test_non_r1_finding_still_uses_code_block():
    """Non-R1 findings (e.g. R4) must still wrap their snippet in a ```python block."""
    md = _build()
    findings_section = md.split("## Code findings")[1]
    r4_block = findings_section.split("Finding 1: R4")[1].split("---")[0]
    assert "```python" in r4_block


# ---------------------------------------------------------------------------
# Fix 4: marks from the current run are included in the download
# ---------------------------------------------------------------------------

def test_marks_from_correct_run_are_used():
    """Status choices keyed to run_number=2 must appear when marks["run_number"]=2."""
    marks_run2 = {
        "run_number":          2,
        "status_gap_0_r2":     "Fixed",
        "status_finding_0_r2": "Not applicable",
        "status_finding_1_r2": "Open",
    }
    md = build_markdown(SAMPLE_REPORT, marks_run2)
    assert "**Status:** Fixed" in md          # gap 0
    assert "**Status:** Not applicable" in md  # finding 0
    assert "**Status:** Open" in md            # finding 1


def test_marks_from_wrong_run_are_ignored():
    """Status keys for a different run_number must not bleed into the output."""
    # run_number=2 but all keys are for run 1 -> everything should default to Open
    marks_mismatch = {
        "run_number":          2,
        "status_gap_0_r1":     "Fixed",      # wrong run
        "status_finding_0_r1": "Fixed",      # wrong run
        "status_finding_1_r1": "Not applicable",  # wrong run
    }
    md = build_markdown(SAMPLE_REPORT, marks_mismatch)
    assert md.count("**Status:** Open") == 3   # all default to Open
    assert "**Status:** Fixed" not in md
