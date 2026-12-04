"""
tests/test_code_check.py
Verifies that each of the 6 code-check rules fires at least once on DEMO_SOURCE
and that none fire on a minimal clean file.
No AI calls, no Streamlit imports.
"""

import pytest
from demo.demo_project import DEMO_SOURCE
from checks.code_check import run

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

DEMO_FILE = {"foodbank_chatbot.py": DEMO_SOURCE}

# A minimal clean Python file with no personal data, no secrets, no writes,
# no log statements containing personal data, and no external service calls.
CLEAN_SOURCE = '''\
"""clean_module.py - deliberately problem-free."""

def add(a, b):
    """Return the sum of two numbers."""
    return a + b


def greet(username):
    """Greet a user by their username (not a PD field name)."""
    print(f"Hello, {username}!")


if __name__ == "__main__":
    result = add(1, 2)
    print(result)
'''

CLEAN_FILE = {"clean_module.py": CLEAN_SOURCE}


# ---------------------------------------------------------------------------
# Helper: collect findings for a specific rule from a files dict
# ---------------------------------------------------------------------------

def findings_for(files_dict: dict, rule: str) -> list:
    return [f for f in run(files_dict) if f["rule"] == rule]


# ---------------------------------------------------------------------------
# Demo tests: each rule must find ≥ 1 issue in DEMO_SOURCE
# ---------------------------------------------------------------------------

def test_rule1_personal_data_found_in_demo():
    """R1: personal-data field assignments are present in the demo."""
    found = findings_for(DEMO_FILE, "R1")
    assert found, (
        "Rule 1 (personal data collected) produced zero findings on DEMO_SOURCE. "
        "Check that personal-data field assignments are still present in demo_project.py."
    )


def test_rule2_no_deletion_found_in_demo():
    """R2: the demo writes to CSV but has no delete/expiry logic."""
    found = findings_for(DEMO_FILE, "R2")
    assert found, (
        "Rule 2 (data stored with no deletion) produced zero findings on DEMO_SOURCE. "
        "Ensure the demo writes to a file without any delete/expiry call."
    )


def test_rule3_data_in_logs_found_in_demo():
    """R3: the demo prints personal-data variables."""
    found = findings_for(DEMO_FILE, "R3")
    assert found, (
        "Rule 3 (personal data in logs) produced zero findings on DEMO_SOURCE. "
        "Ensure the demo has a print/logging call that includes a personal-data variable."
    )


def test_rule4_secrets_found_in_demo():
    """R4: the demo has a hardcoded API key string literal."""
    found = findings_for(DEMO_FILE, "R4")
    assert found, (
        "Rule 4 (secrets in code) produced zero findings on DEMO_SOURCE. "
        "Ensure the demo has a variable like OPENAI_API_KEY assigned a string literal."
    )


def test_rule5_auto_decision_found_in_demo():
    """R5: the demo makes an automated income-threshold decision with no human review."""
    found = findings_for(DEMO_FILE, "R5")
    assert found, (
        "Rule 5 (automatic decision with no human review) produced zero findings on DEMO_SOURCE. "
        "Ensure the demo assigns 'approved'/'rejected' without any human-review keyword nearby."
    )


def test_rule6_external_services_found_in_demo():
    """R6: the demo calls the OpenAI SDK (an external service)."""
    found = findings_for(DEMO_FILE, "R6")
    assert found, (
        "Rule 6 (data sent to outside services) produced zero findings on DEMO_SOURCE. "
        "Ensure the demo has an openai.* call."
    )


# ---------------------------------------------------------------------------
# Clean tests: no rule should fire on the clean sample file
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("rule", ["R1", "R2", "R3", "R4", "R5", "R6"])
def test_no_findings_on_clean_file(rule):
    """No rule should produce a false positive on the clean sample source."""
    found = findings_for(CLEAN_FILE, rule)
    assert not found, (
        f"Rule {rule} produced a false positive on CLEAN_SOURCE: {found}"
    )


# ---------------------------------------------------------------------------
# Targeted tests for the three improvements
# ---------------------------------------------------------------------------

def test_rule1_groups_into_one_finding_per_file():
    """R1 must return exactly one finding per file and list all fields in the snippet."""
    found = findings_for(DEMO_FILE, "R1")
    assert len(found) == 1, (
        f"R1 should produce exactly 1 finding per file, got {len(found)}: {found}"
    )
    snippet = found[0]["snippet"]
    for field in ("name", "email", "income", "student_id"):
        assert field in snippet, (
            f"R1 snippet should list field '{field}' but got: {snippet!r}"
        )


def test_rule4_catches_bare_secret_name():
    """R4 must flag bare names like password = '...' or api_key = '...'."""
    source = 'password = "hunter2"\napi_key = "abc123"\n'
    found = findings_for({"bare_secrets.py": source}, "R4")
    assert len(found) == 2, (
        f"R4 should find 2 bare-name secrets, got {len(found)}: {found}"
    )


def test_rule5_approve_in_code_still_flagged_without_review():
    """'approve' in the decision value no longer suppresses R5; only review-process
    keywords in the surrounding context should suppress it."""
    # 'approve' appears only as the assigned value, NOT as a review keyword nearby.
    source = 'decision = "approve"\n'
    found = findings_for({"auto_approve.py": source}, "R5")
    assert found, (
        "R5 should flag a bare 'approve' assignment with no human-review context nearby."
    )


def test_rule5_suppressed_by_caseworker_keyword():
    """R5 must be suppressed when a caseworker/override/appeal keyword is nearby."""
    source = (
        'decision = "approve"\n'
        '# a caseworker must confirm this decision\n'
    )
    found = findings_for({"with_caseworker.py": source}, "R5")
    assert not found, (
        f"R5 should be suppressed when 'caseworker' is within 10 lines, got: {found}"
    )


def test_rule5_does_not_flag_csv_header_with_eligible_column():
    """R5 must NOT flag a writerow call that lists 'eligible' as a column name."""
    # This reproduces the false positive from the demo file's header row.
    source = 'writer.writerow(["name", "email", "income", "student_id", "eligible"])\n'
    found = findings_for({"header_only.py": source}, "R5")
    assert not found, (
        f"R5 should not flag a CSV header list containing 'eligible', got: {found}"
    )


def test_rule5_flags_assignment_to_eligible_value():
    """R5 must flag a line that assigns a decision value via = without nearby review."""
    # record["eligible"] = "rejected" is a real automated-decision assignment.
    source = 'record["eligible"] = "rejected"\n'
    found = findings_for({"decision_assign.py": source}, "R5")
    assert found, (
        "R5 should flag an assignment of a decision value with no human-review context nearby."
    )
