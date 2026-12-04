"""
scripts/demo_run.py
End-to-end smoke-test: runs code_check, policy_check, and gap_check on the
demo project and prints every gap found.

Usage (from the project root with the .venv active):
    python scripts/demo_run.py
"""

import sys
import os

# Allow imports from the project root (checks/, utils/, demo/) regardless of
# where the script is called from.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from demo.demo_project import DEMO_META, DEMO_SOURCE
from checks import code_check, policy_check, gap_check


def main():
    description = DEMO_META["description_text"]
    form_answers = {k: v for k, v in DEMO_META.items() if k != "description_text"}

    # ── 1. Code check (no AI) ────────────────────────────────────────────────
    print("Running code check …")
    files_dict = {"foodbank_chatbot.py": DEMO_SOURCE}
    findings = code_check.run(files_dict)
    print(f"  {len(findings)} code finding(s) detected.")
    for f in findings:
        print(f"    [{f['rule']}] {f['file']}:{f['line']}  {f['snippet'][:60]}")

    # ── 2. Policy check (AI) ─────────────────────────────────────────────────
    print("\nRunning policy check …")
    policy_result = policy_check.run(description, form_answers)
    claims = policy_result.get("claims", [])
    print(f"  {len(claims)} claim(s) extracted.")
    for c in claims:
        print(f"    [{c.get('area', '?')}] {c.get('claim', '')[:70]}")

    # ── 3. Gap check (AI) ────────────────────────────────────────────────────
    print("\nRunning gap check …")
    gap_result = gap_check.run(claims, findings, form_answers)

    if "error" in gap_result:
        print(f"  ERROR: {gap_result['error']}")

    gaps = gap_result.get("gaps", [])
    print(f"\n{'=' * 60}")
    print(f"GAPS FOUND: {len(gaps)}")
    print(f"{'=' * 60}")
    for i, g in enumerate(gaps, 1):
        print(f"\nGap {i}:")
        print(f"  Claim      : {g.get('claim', '')}")
        print(f"  Quote      : {g.get('claim_quote', '')[:80]}")
        print(f"  Finding    : {g.get('finding_rule', '')}  "
              f"{g.get('file', '')}:{g.get('line', '')}")
        print(f"  Explanation: {g.get('explanation', '')}")
        print(f"  Fix        : {g.get('suggested_fix', '')}")
        print(f"  Ref        : {g.get('framework_ref', '')}")

    finding_notes = gap_result.get("finding_notes", [])
    print(f"\n{'=' * 60}")
    print(f"FINDING NOTES ({len(finding_notes)} enriched):")
    print(f"{'=' * 60}")
    for fn in finding_notes:
        print(f"  [{fn.get('rule', '')}] {fn.get('file', '')}:{fn.get('line', '')}  "
              f"{fn.get('explanation', '')[:70]}")

    print(f"\nDone. {len(gaps)} gap(s) identified.")


if __name__ == "__main__":
    main()
