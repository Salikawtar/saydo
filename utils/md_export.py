"""
utils/md_export.py
Converts the report dict and session fixed/NA marks into a Markdown string.

Public API
----------
build_markdown(report, marks) -> str
    report : dict produced by utils.report_builder.build_report()
    marks  : dict of session-state keys -> status string
             e.g. {"status_gap_0_r1": "Fixed", "status_finding_1_r1": "Open"}
    Returns a Markdown string ready for st.download_button.
"""

from __future__ import annotations

import datetime

_AREAS = ["privacy", "fairness", "transparency", "accountability", "security"]

_AREA_LABEL = {
    "privacy":        "Privacy",
    "fairness":       "Fairness",
    "transparency":   "Transparency",
    "accountability": "Accountability",
    "security":       "Security",
}

_COLOUR_SYMBOL = {
    "red":   "\U0001f534 Red",
    "amber": "\U0001f7e1 Amber",
    "green": "\U0001f7e2 Green",
    "grey":  "\u26aa Grey",
}

_STATUS_DEFAULT = "Open"


def _clean(text: str) -> str:
    """Replace em dashes with a plain hyphen so none appear in the output."""
    return str(text).replace("\u2014", " - ").replace("\u2013", " - ")


def _cell(text: str) -> str:
    """Sanitise text for use inside a Markdown table cell.

    Replaces pipe characters (which would break the table) with "/" and
    collapses newlines to a single space.
    """
    cleaned = _clean(text)
    return cleaned.replace("|", "/").replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


def _status(marks: dict, item_type: str, index: int, run: int) -> str:
    key = f"status_{item_type}_{index}_r{run}"
    return marks.get(key, _STATUS_DEFAULT)


def _meta_table(metadata: dict) -> str:
    rows = [
        ("Tool name",              metadata.get("tool_name", "")),
        ("Team name",              metadata.get("team_name", "")),
        ("Purpose",                metadata.get("purpose", "")),
        ("Who is affected",        metadata.get("who_affected", "")),
        ("Personal data collected", metadata.get("personal_data_collected", "")),
        ("Automated decisions",    metadata.get("makes_automated_decisions", "")),
        ("Human review",           metadata.get("human_review", "")),
        ("Data retention",         metadata.get("data_retention", "")),
        ("AI model / vendor",      metadata.get("ai_model_vendor", "")),
    ]
    lines = ["| Field | Value |", "| --- | --- |"]
    for field, value in rows:
        lines.append(f"| {_cell(field)} | {_cell(value)} |")
    return "\n".join(lines)


def _summary_section(summary: dict) -> str:
    n_gaps     = summary.get("n_gaps", 0)
    n_findings = summary.get("n_findings", 0)
    n_red      = summary.get("n_red", 0)
    n_amber    = summary.get("n_amber", 0)
    n_green    = summary.get("n_green", 0)
    n_grey     = summary.get("n_grey", 0)
    return (
        f"- Areas: {n_red} red, {n_amber} amber, {n_green} green, {n_grey} grey\n"
        f"- Say vs Do gaps: {n_gaps}\n"
        f"- Code findings: {n_findings}"
    )


def _traffic_light_table(area_scores: dict) -> str:
    lines = ["| Area | Colour | Why |", "| --- | --- | --- |"]
    for area in _AREAS:
        score = area_scores.get(area, {})
        colour = _COLOUR_SYMBOL.get(score.get("color", "grey"), "Grey")
        reason = _cell(score.get("reason", "Not assessed."))
        lines.append(f"| {_AREA_LABEL[area]} | {colour} | {reason} |")
    return "\n".join(lines)


def _build_snippet_index(findings: list) -> dict:
    """Build a (rule, file, line) -> snippet lookup from the findings list."""
    idx: dict[tuple, str] = {}
    for f in findings:
        key = (f.get("rule", ""), f.get("file", ""), f.get("line", ""))
        idx[key] = f.get("snippet", "")
    return idx


def _gaps_section(gaps: list, findings: list, marks: dict, run: int) -> str:
    if not gaps:
        return "_No Say vs Do gaps were found._"
    snippet_index = _build_snippet_index(findings)
    parts: list[str] = []
    for idx, gap in enumerate(gaps):
        status = _status(marks, "gap", idx, run)
        claim_quote  = _clean(gap.get("claim_quote", "") or gap.get("claim", ""))
        file_        = _clean(gap.get("file", ""))
        line         = gap.get("line", "")
        rule         = gap.get("finding_rule", "")
        snippet      = _clean(snippet_index.get((rule, file_, line), ""))
        explanation  = _clean(gap.get("explanation", ""))
        fix          = _clean(gap.get("suggested_fix", ""))
        framework    = _clean(gap.get("framework_ref", ""))

        block = [f"### Gap {idx + 1}"]
        block.append(f"**Claim:** {claim_quote}")
        if file_:
            loc = f"`{file_}` line {line}" if line else f"`{file_}`"
            if rule:
                loc += f" ({rule})"
            block.append(f"**Location:** {loc}")
        if snippet:
            block.append(f"**Code line:**\n```python\n{snippet}\n```")
        if explanation:
            block.append(f"**Explanation:** {explanation}")
        if fix:
            block.append(f"**Suggested fix:** {fix}")
        if framework:
            block.append(f"**Framework reference:** {framework}")
        block.append(f"**Status:** {status}")
        parts.append("\n\n".join(block))
    return "\n\n---\n\n".join(parts)


def _findings_section(findings: list, marks: dict, run: int) -> str:
    if not findings:
        return "_No code findings were detected._"
    parts: list[str] = []
    for idx, finding in enumerate(findings):
        status       = _status(marks, "finding", idx, run)
        rule         = finding.get("rule", "")
        file_        = _clean(finding.get("file", ""))
        line         = finding.get("line", "")
        snippet      = _clean(finding.get("snippet", ""))
        explanation  = _clean(finding.get("explanation", ""))
        fix          = _clean(finding.get("fix", ""))
        framework    = _clean(finding.get("framework_ref", ""))

        loc = f"`{file_}` line {line}" if line else f"`{file_}`"
        block = [f"### Finding {idx + 1}: {rule}"]
        block.append(f"**Location:** {loc}")
        if snippet:
            if rule == "R1":
                # snippet is "Personal-data fields collected: name, email, ..."
                # Strip the redundant prefix so the label reads cleanly.
                display = snippet.replace("Personal-data fields collected: ", "")
                block.append(f"**Fields found:** {display}")
            else:
                block.append(f"**Code line:**\n```python\n{snippet}\n```")
        if explanation:
            block.append(f"**Explanation:** {explanation}")
        if fix:
            block.append(f"**Suggested fix:** {fix}")
        if framework:
            block.append(f"**Framework reference:** {framework}")
        block.append(f"**Status:** {status}")
        parts.append("\n\n".join(block))
    return "\n\n---\n\n".join(parts)


def build_markdown(report: dict, marks: dict) -> str:
    """Convert report dict and session marks to a Markdown string.

    Args:
        report: dict from utils.report_builder.build_report().
        marks:  flat dict of st.session_state (or equivalent) containing
                status_gap_<n>_r<run> and status_finding_<n>_r<run> keys.

    Returns:
        A UTF-8 Markdown string.
    """
    metadata    = report.get("metadata", {})
    area_scores = report.get("area_scores", {})
    gaps        = report.get("gaps", [])
    findings    = report.get("findings", [])
    summary     = report.get("summary", {})

    # Determine which run_number scopes the marks
    run = int(marks.get("run_number", 1))

    tool_name = _clean(metadata.get("tool_name", "Project"))
    today     = datetime.date.today().strftime("%Y-%m-%d")

    sections: list[str] = []

    # Title
    sections.append(f"# SayDo Report: {tool_name}")
    sections.append(f"_Date: {today}_")

    # Project details
    sections.append("## Project details\n\n" + _meta_table(metadata))

    # Summary counts
    sections.append("## Summary\n\n" + _summary_section(summary))

    # Traffic light table
    sections.append("## Traffic light scores\n\n" + _traffic_light_table(area_scores))

    # Say vs Do gaps
    sections.append("## Say vs Do gaps\n\n" + _gaps_section(gaps, findings, marks, run))

    # Code findings
    sections.append("## Code findings\n\n" + _findings_section(findings, marks, run))

    # Footer
    sections.append(
        "---\n\n"
        f"Generated by SayDo on {today}. "
        "AI-assisted review: check the results before acting on them."
    )

    return "\n\n".join(sections) + "\n"
