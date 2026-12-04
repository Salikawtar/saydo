"""
utils/report_builder.py
Assembles the final report dict and computes combined traffic-light colours.

Public API
----------
build_report(policy_result, code_findings, gap_result, form_answers) -> dict
    Returns:
    {
        "metadata":    dict,                 # copy of form_answers
        "area_scores": {                     # one entry per area
            "<area>": {
                "color":  "red"|"amber"|"green"|"grey",
                "reason": str,               # why this colour (plain language)
                "policy_color": str,         # original colour from policy check
                "policy_reason": str,        # original reason from policy check
            },
            ...
        },
        "gaps":     list[dict],              # from gap_result["gaps"]
        "findings": list[dict],              # code findings enriched with notes
        "summary": {
            "n_gaps":    int,
            "n_findings": int,
            "n_red":     int,
            "n_amber":   int,
            "n_green":   int,
            "n_grey":    int,
        },
    }
"""

# ---------------------------------------------------------------------------
# Area-to-rule mapping (from PLAN.md Step 9)
# privacy ↔ R1, R2, R3, R6  |  security ↔ R3, R4  |  accountability ↔ R5
# fairness ↔ (none)          |  transparency ↔ R6
# ---------------------------------------------------------------------------
_AREA_RULES: dict[str, set[str]] = {
    "privacy":        {"R1", "R2", "R3", "R6"},
    "security":       {"R3", "R4"},
    "accountability": {"R5"},
    "fairness":       set(),
    "transparency":   {"R6"},
}

_AREAS = ["privacy", "fairness", "transparency", "accountability", "security"]

# Colour precedence: red > amber > green > grey
_COLOUR_RANK = {"red": 3, "amber": 2, "green": 1, "grey": 0}


def _rank(colour: str) -> int:
    return _COLOUR_RANK.get(colour, 0)


def _higher(a: str, b: str) -> str:
    """Return whichever colour has higher precedence."""
    return a if _rank(a) >= _rank(b) else b


def _plural(n: int, singular: str, plural: str) -> str:
    """Return '1 gap' or '2 gaps' etc."""
    return f"{n} {singular if n == 1 else plural}"


def _gap_label(gap: dict) -> str:
    """Return the topic if present, otherwise a truncated claim (max 30 chars)."""
    topic = (gap.get("topic") or "").strip()
    if topic:
        return topic
    claim = (gap.get("claim") or "").strip()
    return claim[:27] + "..." if len(claim) > 30 else claim


def _build_why_note(
    area: str,
    final_colour: str,
    policy_colour: str,
    area_gaps: list,
    finding_rules: set[str],
) -> str:
    """
    Produce a short plain-language note explaining the final colour.
    Examples:
      "Green: policy check passed, no code issues found."
      "Amber: 1 code finding (R1), review recommended."
      "Red: 2 Say vs Do gaps (encryption, 90-day deletion)."
    No em dashes are used; colons and commas only.
    """
    if area == "fairness":
        base = (
            "Code checks cannot measure fairness; "
            "this rating comes from the policy check only."
        )
        if final_colour == "green":
            return f"Green: {base}"
        if final_colour == "amber":
            return f"Amber: {base}"
        if final_colour == "red":
            return f"Red: {base}"
        return f"Grey: {base}"

    if final_colour == "grey":
        if finding_rules:
            rules_str = ", ".join(sorted(finding_rules))
            n = len(finding_rules)
            return (
                f"Grey (not assessed by policy check), but "
                f"{_plural(n, 'code finding', 'code findings')} "
                f"({rules_str}), review recommended."
            )
        return "Grey: this area was not assessed by the policy check."

    if final_colour == "red":
        if area_gaps:
            n = len(area_gaps)
            topics_str = ", ".join(_gap_label(g) for g in area_gaps)
            return (
                f"Red: {_plural(n, 'Say vs Do gap', 'Say vs Do gaps')} "
                f"({topics_str})."
            )
        # Fallback (shouldn't happen)
        final_colour = "amber"

    if final_colour == "amber":
        parts = []
        if finding_rules:
            rules_str = ", ".join(sorted(finding_rules))
            n = len(finding_rules)
            parts.append(
                f"{_plural(n, 'code finding', 'code findings')} ({rules_str})"
            )
        if policy_colour == "amber":
            parts.append("policy check rated this area amber")
        if parts:
            return f"Amber: {', '.join(parts)}."
        return "Amber: flagged for review."

    # Green
    return "Green: policy check passed and no relevant code issues found."


def build_report(
    policy_result: dict,
    code_findings: list,
    gap_result: dict,
    form_answers: dict,
) -> dict:
    """
    Merge policy, code, and gap outputs into a single report dict.

    Colour logic per area:
    1. Start with the policy colour (grey if the area was not scored).
    2. If a grey area has code findings, upgrade to amber.
    3. If any code finding maps to this area → at least amber.
    4. If any gap maps to this area → red (highest priority).
    """
    area_scores_raw: dict = (policy_result or {}).get("area_scores", {})
    claims: list = (policy_result or {}).get("claims", [])

    gaps: list = (gap_result or {}).get("gaps", [])
    finding_notes: list = (gap_result or {}).get("finding_notes", [])
    findings: list = list(code_findings or [])

    # Build a lookup from (rule, file, line) → note dict for enrichment
    note_index: dict[tuple, dict] = {}
    for note in finding_notes:
        key = (note.get("rule"), note.get("file"), int(note.get("line", 0)))
        note_index[key] = note

    # Enrich each code finding with its note fields
    enriched_findings = []
    for f in findings:
        key = (f.get("rule"), f.get("file"), int(f.get("line", 0)))
        note = note_index.get(key, {})
        enriched = dict(f)
        enriched["explanation"] = note.get("explanation", "")
        enriched["fix"] = note.get("suggested_fix", "")
        enriched["framework_ref"] = note.get("framework_ref", "")
        enriched_findings.append(enriched)

    # For each area, collect gaps and finding rules
    area_gaps: dict[str, list] = {a: [] for a in _AREAS}
    area_finding_rules: dict[str, set[str]] = {a: set() for a in _AREAS}

    for gap in gaps:
        rule = gap.get("finding_rule", "")
        for area, rules in _AREA_RULES.items():
            if rule in rules:
                area_gaps[area].append(gap)

    for f in findings:
        rule = f.get("rule", "")
        for area, rules in _AREA_RULES.items():
            if rule in rules:
                area_finding_rules[area].add(rule)

    # Compute final colour for each area
    final_scores: dict[str, dict] = {}
    for area in _AREAS:
        raw = area_scores_raw.get(area, {})
        policy_colour = raw.get("color", "grey")
        policy_reason = raw.get("reason", "Not assessed.")

        final_colour = policy_colour
        gaps_for_area = area_gaps[area]
        finding_rules = area_finding_rules[area]

        # A grey area with findings becomes amber
        if final_colour == "grey" and finding_rules:
            final_colour = "amber"

        # Any finding -> at least amber
        if finding_rules:
            final_colour = _higher(final_colour, "amber")

        # Any gap -> red
        if gaps_for_area:
            final_colour = "red"

        why = _build_why_note(
            area, final_colour, policy_colour, gaps_for_area, finding_rules
        )

        final_scores[area] = {
            "color": final_colour,
            "reason": why,
            "policy_color": policy_colour,
            "policy_reason": policy_reason,
        }

    # Summary counts
    colour_counts = {"red": 0, "amber": 0, "green": 0, "grey": 0}
    for score in final_scores.values():
        c = score["color"]
        if c in colour_counts:
            colour_counts[c] += 1

    summary = {
        "n_gaps": len(gaps),
        "n_findings": len(findings),
        "n_red": colour_counts["red"],
        "n_amber": colour_counts["amber"],
        "n_green": colour_counts["green"],
        "n_grey": colour_counts["grey"],
    }

    return {
        "metadata": dict(form_answers or {}),
        "area_scores": final_scores,
        "claims": claims,
        "gaps": gaps,
        "findings": enriched_findings,
        "summary": summary,
    }
