"""
tests/test_pdf_export.py
Unit tests for utils.pdf_export.build_pdf.
No AI calls, no Streamlit imports.
"""

import pytest
from utils.pdf_export import build_pdf

# ---------------------------------------------------------------------------
# Shared fixture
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
            "explanation":  "The code reads personal data fields.",
            "suggested_fix": "Remove the gender field.",
            "framework_ref": "NIST AI RMF: GOVERN-1.1",
        },
    ],
    "findings": [
        {
            "rule":          "R4",
            "file":          "hiring.py",
            "line":          5,
            "snippet":       "API_KEY = 'sk-test-abc'",
            "explanation":   "A hardcoded API key was found.",
            "fix":           "Move the key to an environment variable.",
            "framework_ref": "AIA: Data Security",
        },
        {
            "rule":          "R1",
            "file":          "hiring.py",
            "line":          12,
            "snippet":       "Personal-data fields collected: name, email",
            "explanation":   "Personal data fields are collected.",
            "fix":           "Minimise data collected.",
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

SAMPLE_MARKS = {
    "run_number":          1,
    "status_gap_0_r1":     "Fixed",
    "status_finding_0_r1": "Open",
    "status_finding_1_r1": "Not applicable",
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_output_starts_with_pdf_header():
    """The returned bytes must begin with the PDF magic bytes."""
    result = build_pdf(SAMPLE_REPORT, SAMPLE_MARKS)
    assert isinstance(result, bytes)
    assert result[:4] == b"%PDF"


def test_pdf_is_not_empty():
    result = build_pdf(SAMPLE_REPORT, SAMPLE_MARKS)
    assert len(result) > 1024  # real PDFs are always larger than 1 KB


def test_empty_report():
    """build_pdf must not crash when given a completely empty report."""
    empty_report = {
        "metadata": {},
        "area_scores": {},
        "gaps": [],
        "findings": [],
        "summary": {},
    }
    result = build_pdf(empty_report, {"run_number": 1})
    assert result[:4] == b"%PDF"


def test_curly_quotes_do_not_crash():
    """Curly quotes in text must be replaced silently, not cause a crash."""
    report_with_quotes = {
        **SAMPLE_REPORT,
        "metadata": {
            **SAMPLE_REPORT["metadata"],
            "tool_name": "\u201cSmart\u201d Hiring Tool",
            "purpose": "It\u2019s an AI tool.",
        },
    }
    result = build_pdf(report_with_quotes, SAMPLE_MARKS)
    assert result[:4] == b"%PDF"


def test_em_dashes_do_not_crash():
    """Em dashes in text must be replaced, not crash the PDF builder."""
    report_with_em = {
        **SAMPLE_REPORT,
        "gaps": [
            {
                **SAMPLE_REPORT["gaps"][0],
                "explanation": "This is a gap\u2014it matters.",
            }
        ],
    }
    result = build_pdf(report_with_em, SAMPLE_MARKS)
    assert result[:4] == b"%PDF"


def test_middle_dot_does_not_crash():
    """Middle dot character must be replaced without crashing."""
    report_with_dot = {
        **SAMPLE_REPORT,
        "findings": [
            {
                **SAMPLE_REPORT["findings"][0],
                "explanation": "Key\u00b7value pair exposed.",
            }
        ],
    }
    result = build_pdf(report_with_dot, SAMPLE_MARKS)
    assert result[:4] == b"%PDF"


def test_no_findings_no_crash():
    """PDF must render cleanly when there are no findings."""
    report = {**SAMPLE_REPORT, "findings": []}
    result = build_pdf(report, {"run_number": 1})
    assert result[:4] == b"%PDF"


def test_no_gaps_no_crash():
    """PDF must render cleanly when there are no gaps."""
    report = {**SAMPLE_REPORT, "gaps": []}
    result = build_pdf(report, {"run_number": 1})
    assert result[:4] == b"%PDF"


# ---------------------------------------------------------------------------
# New tests: cursor bounds + text content (using DEMO data)
# ---------------------------------------------------------------------------

# A realistic report shaped like what build_report produces for the demo project
from demo.demo_project import DEMO_META  # noqa: E402

DEMO_REPORT = {
    "metadata": DEMO_META,
    "area_scores": {
        "privacy":        {"color": "red",   "reason": "Red: data stored with no deletion (R2) and personal data logged (R3)."},
        "fairness":       {"color": "amber", "reason": "Amber: automated income decision flagged by code check (R5)."},
        "transparency":   {"color": "green", "reason": "Green: privacy notice covers all required areas."},
        "accountability": {"color": "amber", "reason": "Amber: no human review step found in code (R5)."},
        "security":       {"color": "red",   "reason": "Red: hardcoded API key found (R4) and personal data sent to external service (R6)."},
    },
    "gaps": [
        {
            "claim":        "No personal data is logged or printed to the console.",
            "claim_quote":  "No personal data is logged or printed to the console.",
            "finding_rule": "R3",
            "file":         "foodbank_chatbot.py",
            "line":         18,
            "explanation":  "The main() function calls print() with name, email, income and student_id.",
            "suggested_fix": "Remove the log line or redact personal fields before logging.",
            "framework_ref": "NIST AI RMF: GOVERN-1.3",
        },
        {
            "claim":        "Data is deleted after 90 days.",
            "claim_quote":  "Data is deleted after 90 days in accordance with our retention policy.",
            "finding_rule": "R2",
            "file":         "foodbank_chatbot.py",
            "line":         10,
            "explanation":  "The CSV writer has no corresponding delete or expiry logic.",
            "suggested_fix": "Add a scheduled job that removes rows older than 90 days.",
            "framework_ref": "AIA: Data Lifecycle Management",
        },
    ],
    "findings": [
        {
            "rule":          "R3",
            "file":          "foodbank_chatbot.py",
            "line":          18,
            "snippet":       "print(f'[LOG] Processing application: name={record[name]}, email={record[email]}')",
            "explanation":   "Personal data (name, email, income, student_id) is printed to stdout.",
            "fix":           "Remove the print statement or replace personal fields with a session ID.",
            "framework_ref": "NIST AI RMF: GOVERN-1.3",
        },
        {
            "rule":          "R4",
            "file":          "foodbank_chatbot.py",
            "line":          6,
            "snippet":       "OPENAI_API_KEY = 'DEMO-FAKE-KEY-123'",
            "explanation":   "A hardcoded API key is present in the source file.",
            "fix":           "Move the key to a .env file and load it with python-dotenv.",
            "framework_ref": "AIA: Data Security",
        },
    ],
    "summary": {
        "n_gaps": 2, "n_findings": 2,
        "n_red": 2, "n_amber": 2, "n_green": 1, "n_grey": 0,
    },
}

DEMO_MARKS = {"run_number": 1}


def _build_demo_uncompressed() -> bytes:
    """Build the demo PDF with compression disabled so raw text is searchable."""
    import utils.pdf_export as _mod
    from fpdf import FPDF, XPos, YPos

    # Build via the public function, then re-generate without compression by
    # constructing a fresh _SayDoPDF and calling the same helpers.
    import datetime
    today = datetime.date.today().strftime("%Y-%m-%d")
    tool_name = _mod._safe(DEMO_META.get("tool_name", "Project"))

    pdf = _mod._SayDoPDF(tool_name=tool_name, today=today)
    pdf.set_compression(False)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(left=15, top=20, right=15)
    pdf.add_page()

    _mod._add_title(pdf, tool_name, today)
    _mod._add_meta_table(pdf, DEMO_META)
    _mod._add_area_boxes(pdf, DEMO_REPORT["area_scores"])
    _mod._add_gaps_section(pdf, DEMO_REPORT["gaps"], DEMO_REPORT["findings"], DEMO_MARKS, 1)
    _mod._add_findings_section(pdf, DEMO_REPORT["findings"], DEMO_MARKS, 1)

    return bytes(pdf.output())


def test_demo_pdf_text_contains_expected_labels():
    """With compression off the raw bytes must contain key label strings."""
    raw = _build_demo_uncompressed()
    text = raw.decode("latin-1", errors="replace")
    for label in ("Code line:", "Why it matters:", "Fix:", "Status:"):
        assert label in text, f"Expected label {label!r} not found in PDF text"


def test_demo_pdf_cursor_stays_in_bounds():
    """Every cell/multi_cell call must leave the cursor within the printable area.

    We instrument _SayDoPDF by wrapping its cell() and multi_cell() methods to
    record the X position after every call, then assert none exceed the right
    edge of the printable area.
    """
    import utils.pdf_export as _mod
    import datetime

    today = datetime.date.today().strftime("%Y-%m-%d")
    tool_name = _mod._safe(DEMO_META.get("tool_name", "Project"))

    pdf = _mod._SayDoPDF(tool_name=tool_name, today=today)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(left=15, top=20, right=15)

    recorded_x: list[float] = []

    _orig_cell = pdf.cell
    _orig_multi = pdf.multi_cell

    def _tracking_cell(*args, **kwargs):
        result = _orig_cell(*args, **kwargs)
        recorded_x.append(pdf.get_x())
        return result

    def _tracking_multi(*args, **kwargs):
        result = _orig_multi(*args, **kwargs)
        recorded_x.append(pdf.get_x())
        return result

    pdf.cell = _tracking_cell
    pdf.multi_cell = _tracking_multi

    pdf.add_page()
    _mod._add_title(pdf, tool_name, today)
    _mod._add_meta_table(pdf, DEMO_META)
    _mod._add_area_boxes(pdf, DEMO_REPORT["area_scores"])
    _mod._add_gaps_section(pdf, DEMO_REPORT["gaps"], DEMO_REPORT["findings"], DEMO_MARKS, 1)
    _mod._add_findings_section(pdf, DEMO_REPORT["findings"], DEMO_MARKS, 1)

    right_edge = pdf.w - pdf.r_margin
    violations = [x for x in recorded_x if x > right_edge + 0.5]  # 0.5 mm tolerance
    assert not violations, (
        f"{len(violations)} cursor position(s) exceeded right margin "
        f"({right_edge:.1f} mm): {violations[:5]}"
    )


def test_demo_pdf_at_most_7_pages():
    """The demo PDF must fit in at most 7 pages (was 14 before the pagination fix)."""
    import datetime
    import utils.pdf_export as _mod

    today = datetime.date.today().strftime("%Y-%m-%d")
    tool_name = _mod._safe(DEMO_META.get("tool_name", "Project"))

    pdf = _mod._SayDoPDF(tool_name=tool_name, today=today)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(left=15, top=20, right=15)
    pdf.add_page()

    _mod._add_title(pdf, tool_name, today)
    _mod._add_meta_table(pdf, DEMO_META)
    _mod._add_area_boxes(pdf, DEMO_REPORT["area_scores"])
    _mod._add_gaps_section(pdf, DEMO_REPORT["gaps"], DEMO_REPORT["findings"], DEMO_MARKS, 1)
    _mod._add_findings_section(pdf, DEMO_REPORT["findings"], DEMO_MARKS, 1)

    page_count = pdf.page_no()
    assert page_count <= 7, (
        f"Demo PDF has {page_count} pages; expected at most 7"
    )
