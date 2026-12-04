"""
tests/test_report_builder.py
Unit tests for utils/report_builder.py

All inputs are hand-crafted; no AI calls are made.
"""

import pytest
from utils.report_builder import build_report

# ---------------------------------------------------------------------------
# Shared fixtures / helpers
# ---------------------------------------------------------------------------

_AREAS = ["privacy", "fairness", "transparency", "accountability", "security"]


def _policy(colors: dict[str, str]) -> dict:
    """Build a minimal policy_result with given area colours."""
    return {
        "claims": [],
        "area_scores": {
            area: {"color": colors.get(area, "green"), "reason": f"Policy reason for {area}."}
            for area in _AREAS
        },
    }


def _finding(rule: str, file: str = "demo.py", line: int = 10) -> dict:
    return {"rule": rule, "file": file, "line": line, "snippet": f"# {rule} snippet"}


def _note(rule: str, file: str = "demo.py", line: int = 10) -> dict:
    return {
        "rule": rule,
        "file": file,
        "line": line,
        "explanation": f"Plain-language note for {rule}.",
        "suggested_fix": f"Fix for {rule}.",
        "framework_ref": f"NIST ref for {rule}.",
    }


def _gap(rule: str, file: str = "demo.py", line: int = 10) -> dict:
    return {
        "claim": "Team claims X",
        "claim_quote": "We promise X",
        "finding_rule": rule,
        "file": file,
        "line": line,
        "explanation": f"Gap explanation for {rule}.",
        "suggested_fix": f"Gap fix for {rule}.",
        "framework_ref": f"NIST gap ref for {rule}.",
    }


# ---------------------------------------------------------------------------
# Test: output shape is always correct
# ---------------------------------------------------------------------------

def test_output_keys_present():
    report = build_report(
        policy_result=_policy({}),
        code_findings=[],
        gap_result={"gaps": [], "finding_notes": []},
        form_answers={"tool_name": "TestBot"},
    )
    assert set(report.keys()) == {"metadata", "area_scores", "claims", "gaps", "findings", "summary"}
    for area in _AREAS:
        assert area in report["area_scores"]
        score = report["area_scores"][area]
        assert "color" in score
        assert "reason" in score
        assert "policy_color" in score
        assert "policy_reason" in score
    summary = report["summary"]
    for key in ("n_gaps", "n_findings", "n_red", "n_amber", "n_green", "n_grey"):
        assert key in summary


def test_metadata_is_copy_of_form_answers():
    answers = {"tool_name": "FoodBot", "purpose": "Help students"}
    report = build_report(
        policy_result=_policy({}),
        code_findings=[],
        gap_result={"gaps": [], "finding_notes": []},
        form_answers=answers,
    )
    assert report["metadata"] == answers
    # Must be a copy, not the same object
    assert report["metadata"] is not answers


# ---------------------------------------------------------------------------
# Test: colour escalation rules
# ---------------------------------------------------------------------------

def test_green_stays_green_when_no_findings_or_gaps():
    report = build_report(
        policy_result=_policy({"privacy": "green"}),
        code_findings=[],
        gap_result={"gaps": [], "finding_notes": []},
        form_answers={},
    )
    assert report["area_scores"]["privacy"]["color"] == "green"


def test_code_finding_upgrades_green_to_amber():
    """An R1 finding maps to privacy; green → amber."""
    report = build_report(
        policy_result=_policy({"privacy": "green"}),
        code_findings=[_finding("R1")],
        gap_result={"gaps": [], "finding_notes": [_note("R1")]},
        form_answers={},
    )
    assert report["area_scores"]["privacy"]["color"] == "amber"


def test_code_finding_upgrades_grey_to_amber():
    """A grey (not-assessed) area with any finding becomes amber."""
    report = build_report(
        policy_result=_policy({"security": "grey"}),
        code_findings=[_finding("R4", line=5)],
        gap_result={"gaps": [], "finding_notes": [_note("R4", line=5)]},
        form_answers={},
    )
    assert report["area_scores"]["security"]["color"] == "amber"


def test_gap_makes_area_red():
    """An R4 gap maps to security; colour -> red regardless of policy colour."""
    report = build_report(
        policy_result=_policy({"security": "green"}),
        code_findings=[_finding("R4", line=20)],
        gap_result={
            "gaps": [_gap("R4", line=20)],
            "finding_notes": [_note("R4", line=20)],
        },
        form_answers={},
    )
    assert report["area_scores"]["security"]["color"] == "red"


def test_gap_overrides_amber():
    """Gap -> red even if the starting colour was already amber."""
    report = build_report(
        policy_result=_policy({"transparency": "amber"}),
        code_findings=[_finding("R6", line=7)],
        gap_result={
            "gaps": [_gap("R6", line=7)],
            "finding_notes": [_note("R6", line=7)],
        },
        form_answers={},
    )
    assert report["area_scores"]["transparency"]["color"] == "red"


def test_unrelated_finding_does_not_affect_unrelated_area():
    """R4 (security only) must not change privacy colour."""
    report = build_report(
        policy_result=_policy({"privacy": "green", "security": "green"}),
        code_findings=[_finding("R4", line=3)],
        gap_result={"gaps": [], "finding_notes": [_note("R4", line=3)]},
        form_answers={},
    )
    assert report["area_scores"]["privacy"]["color"] == "green"
    assert report["area_scores"]["security"]["color"] == "amber"


def test_r5_affects_accountability_only_not_fairness():
    """Rule 5 maps to accountability only; fairness has no code rules."""
    report = build_report(
        policy_result=_policy({"accountability": "green", "fairness": "green"}),
        code_findings=[_finding("R5", line=15)],
        gap_result={"gaps": [], "finding_notes": [_note("R5", line=15)]},
        form_answers={},
    )
    assert report["area_scores"]["accountability"]["color"] == "amber"
    # fairness has no code rules: stays green
    assert report["area_scores"]["fairness"]["color"] == "green"


def test_r3_affects_privacy_and_security():
    """Rule 3 maps to privacy and security (not transparency)."""
    report = build_report(
        policy_result=_policy({"privacy": "green", "security": "green", "transparency": "green"}),
        code_findings=[_finding("R3", line=9)],
        gap_result={"gaps": [], "finding_notes": [_note("R3", line=9)]},
        form_answers={},
    )
    assert report["area_scores"]["privacy"]["color"] == "amber"
    assert report["area_scores"]["security"]["color"] == "amber"
    assert report["area_scores"]["transparency"]["color"] == "green"


def test_r6_affects_privacy_and_transparency():
    """Rule 6 maps to privacy and transparency."""
    report = build_report(
        policy_result=_policy({"privacy": "green", "transparency": "green"}),
        code_findings=[_finding("R6", line=12)],
        gap_result={"gaps": [], "finding_notes": [_note("R6", line=12)]},
        form_answers={},
    )
    assert report["area_scores"]["privacy"]["color"] == "amber"
    assert report["area_scores"]["transparency"]["color"] == "amber"


# ---------------------------------------------------------------------------
# Test: reason note is non-empty and contains colour name
# ---------------------------------------------------------------------------

def test_reason_note_contains_colour():
    report = build_report(
        policy_result=_policy({"privacy": "green"}),
        code_findings=[_finding("R1", line=5)],
        gap_result={"gaps": [], "finding_notes": [_note("R1", line=5)]},
        form_answers={},
    )
    reason = report["area_scores"]["privacy"]["reason"]
    assert reason  # non-empty
    assert "Amber" in reason or "amber" in reason


def test_red_reason_mentions_gap():
    report = build_report(
        policy_result=_policy({"security": "green"}),
        code_findings=[_finding("R4", line=2)],
        gap_result={
            "gaps": [_gap("R4", line=2)],
            "finding_notes": [_note("R4", line=2)],
        },
        form_answers={},
    )
    reason = report["area_scores"]["security"]["reason"]
    assert "Red" in reason or "red" in reason
    assert "gap" in reason.lower()


def test_red_reason_names_gaps_by_claim():
    """Red note must include the claim text, not rule codes."""
    gap1 = {**_gap("R4", line=2), "claim": "No secrets in source code"}
    gap2 = {**_gap("R4", line=3), "claim": "API keys stored securely"}
    report = build_report(
        policy_result=_policy({"security": "green"}),
        code_findings=[_finding("R4", line=2), _finding("R4", line=3)],
        gap_result={
            "gaps": [gap1, gap2],
            "finding_notes": [_note("R4", line=2), _note("R4", line=3)],
        },
        form_answers={},
    )
    reason = report["area_scores"]["security"]["reason"]
    assert "No secrets in source code" in reason
    assert "API keys stored securely" in reason
    assert "2" in reason


def test_no_em_dash_in_any_note():
    """No user-facing note should contain an em dash."""
    # R1 finding -> privacy amber; R6 gap -> transparency red; grey area
    report = build_report(
        policy_result=_policy({"privacy": "green", "transparency": "amber",
                               "accountability": "grey"}),
        code_findings=[_finding("R1", line=1), _finding("R6", line=5)],
        gap_result={
            "gaps": [_gap("R6", line=5)],
            "finding_notes": [_note("R1", line=1), _note("R6", line=5)],
        },
        form_answers={},
    )
    for area, score in report["area_scores"].items():
        assert "\u2014" not in score["reason"], (
            f"Em dash found in {area} note: {score['reason']!r}"
        )


def test_fairness_note_mentions_policy_check_only():
    """Fairness note must say code checks cannot measure fairness."""
    report = build_report(
        policy_result=_policy({"fairness": "green"}),
        code_findings=[],
        gap_result={"gaps": [], "finding_notes": []},
        form_answers={},
    )
    reason = report["area_scores"]["fairness"]["reason"]
    assert "policy check" in reason.lower()
    assert "fairness" in reason.lower()


# ---------------------------------------------------------------------------
# Test: finding enrichment
# ---------------------------------------------------------------------------

def test_findings_enriched_with_notes():
    finding = _finding("R1", line=11)
    note = _note("R1", line=11)
    report = build_report(
        policy_result=_policy({}),
        code_findings=[finding],
        gap_result={"gaps": [], "finding_notes": [note]},
        form_answers={},
    )
    assert len(report["findings"]) == 1
    enriched = report["findings"][0]
    assert enriched["explanation"] == note["explanation"]
    assert enriched["fix"] == note["suggested_fix"]
    assert enriched["framework_ref"] == note["framework_ref"]
    # Original fields must still be present
    assert enriched["rule"] == "R1"
    assert enriched["line"] == 11


def test_findings_without_matching_note_get_empty_strings():
    finding = _finding("R2", line=4)
    report = build_report(
        policy_result=_policy({}),
        code_findings=[finding],
        gap_result={"gaps": [], "finding_notes": []},  # no notes
        form_answers={},
    )
    enriched = report["findings"][0]
    assert enriched["explanation"] == ""
    assert enriched["fix"] == ""
    assert enriched["framework_ref"] == ""


# ---------------------------------------------------------------------------
# Test: summary counts
# ---------------------------------------------------------------------------

def test_summary_counts_all_green():
    report = build_report(
        policy_result=_policy({a: "green" for a in _AREAS}),
        code_findings=[],
        gap_result={"gaps": [], "finding_notes": []},
        form_answers={},
    )
    s = report["summary"]
    assert s["n_gaps"] == 0
    assert s["n_findings"] == 0
    assert s["n_green"] == 5
    assert s["n_red"] == 0
    assert s["n_amber"] == 0
    assert s["n_grey"] == 0


def test_summary_counts_mixed():
    # New mapping: R1 -> privacy; R5 -> accountability; R4 -> security
    # R4 gap -> security red
    # R1 finding -> privacy amber
    # R5 finding -> accountability amber
    # fairness: no code rules, stays green
    # transparency: no R4/R5/R1 mapping; stays green
    report = build_report(
        policy_result=_policy({a: "green" for a in _AREAS}),
        code_findings=[_finding("R1", line=1), _finding("R5", line=2), _finding("R4", line=3)],
        gap_result={
            "gaps": [_gap("R4", line=3)],
            "finding_notes": [
                _note("R1", line=1),
                _note("R5", line=2),
                _note("R4", line=3),
            ],
        },
        form_answers={},
    )
    s = report["summary"]
    assert s["n_findings"] == 3
    assert s["n_gaps"] == 1
    # security: gap on R4 -> red
    assert report["area_scores"]["security"]["color"] == "red"
    # privacy: R1 finding -> amber
    assert report["area_scores"]["privacy"]["color"] == "amber"
    # accountability: R5 finding -> amber
    assert report["area_scores"]["accountability"]["color"] == "amber"
    # fairness: no code rules, stays green
    assert report["area_scores"]["fairness"]["color"] == "green"
    # transparency: no relevant findings, stays green
    assert report["area_scores"]["transparency"]["color"] == "green"
    assert s["n_red"] == 1
    assert s["n_amber"] == 2
    assert s["n_green"] == 2


# ---------------------------------------------------------------------------
# Test: empty / None inputs don't crash
# ---------------------------------------------------------------------------

def test_empty_inputs():
    report = build_report(
        policy_result={},
        code_findings=[],
        gap_result={},
        form_answers={},
    )
    assert len(report["area_scores"]) == 5
    for area in _AREAS:
        assert report["area_scores"][area]["color"] == "grey"


def test_none_inputs():
    report = build_report(
        policy_result=None,
        code_findings=None,
        gap_result=None,
        form_answers=None,
    )
    assert len(report["area_scores"]) == 5
    assert report["metadata"] == {}
    assert report["findings"] == []
    assert report["gaps"] == []
