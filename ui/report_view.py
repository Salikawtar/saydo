"""
ui/report_view.py
Renders the unified responsible-AI report in the main area.

Public API
----------
render(report)        -- renders the full report after a run
render_empty_state()  -- renders the placeholder shown before the first run
"""

import datetime
import html as _html
import re

import streamlit as st

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_AREAS = ["privacy", "fairness", "transparency", "accountability", "security"]

_AREA_LABEL = {
    "privacy":        "Privacy",
    "fairness":       "Fairness",
    "transparency":   "Transparency",
    "accountability": "Accountability",
    "security":       "Security",
}

_TILE_COLORS = {
    "red":   {"bg": "#FEF2F2", "bd": "#FECACA", "fg": "#B91C1C", "label": "RED"},
    "amber": {"bg": "#FFFBEB", "bd": "#FDE68A", "fg": "#B45309", "label": "AMBER"},
    "green": {"bg": "#F0FDF4", "bd": "#BBF7D0", "fg": "#15803D", "label": "GREEN"},
    "grey":  {"bg": "#F3F4F6", "bd": "#D1D5DB", "fg": "#374151", "label": "GREY"},
}

_STATUS_OPTIONS = ["Open", "Fixed", "Not applicable"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean(text: str) -> str:
    """Replace em dashes and en dashes with a plain hyphen so none appear in the UI."""
    return text.replace("\u2014", " - ").replace("\u2013", " - ")


def _plural(n: int, singular: str, plural_form: str) -> str:
    return f"{n} {singular if n == 1 else plural_form}"


def _status_key(item_type: str, index: int, run: int) -> str:
    """Build a stable, run-scoped session_state key for the status radio."""
    return f"status_{item_type}_{index}_r{run}"


def _build_snippet_index(findings: list) -> dict:
    """Build a lookup (rule, file, line) -> snippet for use by gap panels."""
    idx: dict[tuple, str] = {}
    for f in findings:
        key = (f.get("rule", ""), f.get("file", ""), f.get("line", ""))
        idx[key] = f.get("snippet", "")
    return idx


def _summary_line(summary: dict) -> str:
    """Build the one-line summary string shown at the top of the report."""
    n_gaps = summary.get("n_gaps", 0)
    n_findings = summary.get("n_findings", 0)
    n_red = summary.get("n_red", 0)
    n_amber = summary.get("n_amber", 0)
    n_green = summary.get("n_green", 0)
    n_grey = summary.get("n_grey", 0)

    colour_parts = []
    if n_red:
        colour_parts.append(f"{n_red} red")
    if n_amber:
        colour_parts.append(f"{n_amber} amber")
    if n_green:
        colour_parts.append(f"{n_green} green")
    if n_grey:
        colour_parts.append(f"{n_grey} grey")

    colour_str = ", ".join(colour_parts) if colour_parts else "no areas scored"
    gaps_str = _plural(n_gaps, "Say vs Do gap", "Say vs Do gaps")
    findings_str = _plural(n_findings, "code finding", "code findings")
    return f"Areas: {colour_str} | {gaps_str} | {findings_str}"


def _download_filename(tool_name: str) -> str:
    """Build saydo-report-<slug>-<date>.md."""
    slug = re.sub(r"[^a-z0-9]+", "-", tool_name.lower()).strip("-") or "report"
    today = datetime.date.today().strftime("%Y-%m-%d")
    return f"saydo-report-{slug}-{today}.md"


def _merge_gaps(gaps: list) -> list:
    """Merge gap dicts that share the same claim text into a single entry.

    The merged gap keeps the first gap's metadata (explanation, fix, framework_ref,
    claim_quote, topic) and collects all (rule, file, line) pairs into a list under
    the key 'locations'.  It also retains the original single-location keys for
    backwards compatibility with the snippet index.
    """
    seen: dict[str, dict] = {}
    order: list[str] = []
    for g in gaps:
        key = g.get("claim", "")
        if key not in seen:
            merged = dict(g)
            merged["locations"] = [{
                "rule": g.get("finding_rule", ""),
                "file": g.get("file", ""),
                "line": g.get("line", ""),
            }]
            seen[key] = merged
            order.append(key)
        else:
            existing = seen[key]
            loc = {
                "rule": g.get("finding_rule", ""),
                "file": g.get("file", ""),
                "line": g.get("line", ""),
            }
            # Avoid exact duplicate locations
            if loc not in existing["locations"]:
                existing["locations"].append(loc)
            # Merge topics: collect unique topics
            new_topic = g.get("topic", "")
            existing_topic = existing.get("topic", "")
            if new_topic and new_topic not in existing_topic:
                existing["topic"] = (
                    f"{existing_topic}, {new_topic}" if existing_topic else new_topic
                )
    return [seen[k] for k in order]


def _gap_areas(gap: dict) -> str:
    """Return a deduplicated area string for a gap based on its finding rules."""
    from checks.gap_check import _FRAMEWORK_REFS  # noqa: PLC0415 (lazy import OK)
    _RULE_TO_AREAS: dict[str, list[str]] = {
        "R1": ["Privacy"],
        "R2": ["Privacy"],
        "R3": ["Privacy", "Security"],
        "R4": ["Security"],
        "R5": ["Accountability"],
        "R6": ["Privacy", "Transparency"],
    }
    areas_seen: list[str] = []
    for loc in gap.get("locations", [{"rule": gap.get("finding_rule", "")}]):
        for area in _RULE_TO_AREAS.get(loc.get("rule", ""), []):
            if area not in areas_seen:
                areas_seen.append(area)
    return ", ".join(areas_seen) if areas_seen else ""


# ---------------------------------------------------------------------------
# Empty state (shown before first run)
# ---------------------------------------------------------------------------

def render_empty_state() -> None:
    """Render a placeholder card shown before any run."""
    st.markdown(
        '<div style="background:#fff;border:1px solid #E2E8F0;border-radius:14px;'
        'padding:48px;text-align:center;margin-top:12px">'
        '<div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;'
        'font-size:24px;color:#0F172A">Your report will appear here</div>'
        '<p style="color:#475569;margin:10px auto 0;max-width:460px;line-height:1.5">'
        "Fill in the form on the left, or click <b>Load demo project</b>, "
        "then <b>Run checks</b>.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Area tiles  (CSS grid so they wrap and stay the same height)
# ---------------------------------------------------------------------------

def _extract_topics(reason: str) -> str:
    """Pull topic names from a reason string like 'Red: 2 gaps (Foo, Bar).'"""
    m = re.search(r"\(([^)]+)\)", reason)
    if m:
        return m.group(1)
    return ""


def _render_tiles(area_scores: dict, gaps: list) -> None:
    """Render five coloured area boxes in a responsive CSS grid."""
    # Build a per-area set of topics from merged gaps
    _RULE_TO_AREAS: dict[str, list[str]] = {
        "R1": ["privacy"],
        "R2": ["privacy"],
        "R3": ["privacy", "security"],
        "R4": ["security"],
        "R5": ["accountability"],
        "R6": ["privacy", "transparency"],
    }
    area_topics: dict[str, list[str]] = {a: [] for a in _AREAS}
    for g in gaps:
        topic = _clean(g.get("topic", ""))
        if not topic:
            continue
        rule = g.get("finding_rule", "")
        for area in _RULE_TO_AREAS.get(rule, []):
            if topic not in area_topics[area]:
                area_topics[area].append(topic)

    tiles_html = ""
    for area in _AREAS:
        score = area_scores.get(area, {"color": "grey", "reason": "Not assessed."})
        colour = score.get("color", "grey")
        c = _TILE_COLORS.get(colour, _TILE_COLORS["grey"])
        label = _html.escape(_AREA_LABEL[area])
        topics = area_topics[area]
        n_topics = len(topics)
        if topics:
            topic_str = _html.escape(
                f"{n_topics} {'gap' if n_topics == 1 else 'gaps'}: "
                + ", ".join(topics)
            )
        else:
            # Fall back to the reason note with parenthesised part stripped
            raw_reason = _clean(score.get("reason", "Not assessed."))
            topic_str = _html.escape(raw_reason)

        tiles_html += (
            f'<div style="background:{c["bg"]};border:1px solid {c["bd"]};'
            f'border-radius:12px;padding:14px;overflow-wrap:break-word;'
            f'word-break:normal;height:100%;box-sizing:border-box">'
            # Screen-reader-only colour label (visually hidden)
            f'<span style="position:absolute;width:1px;height:1px;padding:0;margin:-1px;'
            f'overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0">'
            f'{c["label"]}</span>'
            f'<div style="font-weight:600;margin:0 0 6px">{label}</div>'
            f'<div style="color:#475569;font-size:12px;line-height:1.4">'
            f'{topic_str}</div>'
            f'</div>'
        )

    st.markdown(
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));'
        f'gap:10px;align-items:stretch;margin-bottom:4px">{tiles_html}</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Gaps tab
# ---------------------------------------------------------------------------

def _render_gaps_tab(gaps: list, snippet_index: dict, run: int) -> None:
    """Render the Say vs Do gaps tab (merged by claim)."""
    if not gaps:
        st.success("No Say vs Do gaps were found.")
        return

    merged = _merge_gaps(gaps)
    n = len(merged)
    st.caption(
        f"{_plural(n, 'gap', 'gaps')} found where a policy claim is "
        "contradicted by code evidence."
    )

    for idx, gap in enumerate(merged):
        claim = _clean(gap.get("claim", "(no claim text)"))
        claim_quote = _clean(gap.get("claim_quote", ""))
        topic = _clean(gap.get("topic", claim[:40]))
        locations = gap.get("locations", [])
        explanation = _clean(gap.get("explanation", ""))
        fix = _clean(gap.get("suggested_fix", ""))
        framework_ref = _clean(gap.get("framework_ref", ""))

        # Compute area string from all locations
        _RULE_TO_AREAS: dict[str, list[str]] = {
            "R1": ["Privacy"], "R2": ["Privacy"],
            "R3": ["Privacy", "Security"], "R4": ["Security"],
            "R5": ["Accountability"], "R6": ["Privacy", "Transparency"],
        }
        areas_seen: list[str] = []
        for loc in locations:
            for a in _RULE_TO_AREAS.get(loc.get("rule", ""), []):
                if a not in areas_seen:
                    areas_seen.append(a)
        areas_str = " · ".join(areas_seen)

        title = f"Gap {idx + 1}: {topic}"
        if areas_str:
            title += f" · {areas_str}"

        # Open only the first gap by default
        with st.expander(title, expanded=(idx == 0)):
            # What it says / What the code does
            left, right = st.columns(2)
            with left:
                st.markdown(
                    '<div style="background:#F8FAFC;border-radius:10px;padding:14px">'
                    '<div style="font-size:11px;font-weight:600;letter-spacing:.6px;'
                    'text-transform:uppercase;color:#475569;margin-bottom:6px">'
                    "WHAT IT SAYS</div>"
                    f'<div style="font-size:15px;line-height:1.5">'
                    f'"{_html.escape(claim_quote or claim)}"</div>'
                    "</div>",
                    unsafe_allow_html=True,
                )
            with right:
                for loc_idx, loc in enumerate(locations):
                    rule = loc.get("rule", "")
                    file_ = loc.get("file", "")
                    line = loc.get("line", "")
                    snippet = snippet_index.get((rule, file_, line), "")
                    loc_label = (
                        f"WHAT THE CODE DOES"
                        + (f" - line {line}" if line else "")
                        + (f" ({rule})" if rule else "")
                    )
                    if loc_idx > 0:
                        st.markdown(
                            '<hr style="border:0;border-top:1px solid #E2E8F0;'
                            'margin:8px 0 4px">',
                            unsafe_allow_html=True,
                        )
                    st.markdown(
                        f'<div style="font-size:11px;font-weight:600;letter-spacing:.6px;'
                        f'text-transform:uppercase;color:#475569;margin-bottom:6px">'
                        f'{_html.escape(loc_label)}</div>',
                        unsafe_allow_html=True,
                    )
                    if snippet:
                        st.code(snippet, language="python")
                    else:
                        st.markdown(
                            f'<span style="color:#475569;font-size:13px">'
                            f'`{_html.escape(file_)}` line {line}</span>',
                            unsafe_allow_html=True,
                        )

            if explanation:
                st.markdown(f"**Why it matters:** {explanation}")
            if fix:
                st.markdown(f"**Fix:** {fix}")
            if framework_ref:
                st.caption(f"Framework reference: {framework_ref}")

            st.radio(
                "Status",
                options=_STATUS_OPTIONS,
                key=_status_key("gap", idx, run),
                horizontal=True,
                label_visibility="collapsed",
            )


# ---------------------------------------------------------------------------
# Findings tab
# ---------------------------------------------------------------------------

_RULE_LABEL = {
    "R1": "Personal data collected",
    "R2": "Data stored with no deletion",
    "R3": "Personal data in logs",
    "R4": "Secrets in code",
    "R5": "Automatic decision, no human review",
    "R6": "Data sent to outside services",
}


def _render_findings_tab(findings: list, run: int) -> None:
    """Render the Code findings tab as collapsible expanders, closed by default."""
    if not findings:
        st.info("No code findings were detected.")
        return

    for idx, finding in enumerate(findings):
        rule = finding.get("rule", "")
        file_ = finding.get("file", "")
        line = finding.get("line", "")
        snippet = finding.get("snippet", "")
        explanation = _clean(finding.get("explanation", ""))
        fix = _clean(finding.get("fix", ""))
        framework_ref = _clean(finding.get("framework_ref", ""))

        rule_label = _RULE_LABEL.get(rule, rule)
        title = f"{rule} · {rule_label} · line {line}" if line else f"{rule} · {rule_label}"

        with st.expander(title, expanded=False):
            if snippet:
                if rule == "R1":
                    # R1 snippet is "Personal-data fields collected: name, email, ..."
                    # Show as plain text, not a code block.
                    display = snippet.replace("Personal-data fields collected: ", "")
                    st.markdown(f"**Fields found:** {display}")
                else:
                    st.code(snippet, language="python")
            if explanation:
                st.markdown(f"_{explanation}_")
            if fix:
                st.markdown(f"**Fix:** {fix}")
            if framework_ref:
                st.caption(f"Framework: {framework_ref}")

            st.radio(
                "Status",
                options=_STATUS_OPTIONS,
                key=_status_key("finding", idx, run),
                horizontal=True,
                label_visibility="collapsed",
            )


# ---------------------------------------------------------------------------
# Claims tab
# ---------------------------------------------------------------------------

def _render_claims_tab(claims: list, gaps: list) -> None:
    """Render the Claims found tab.

    Each claim is a dict: {claim, area, source}.
    Claims whose text appears in a gap are marked 'contradicted by code'.
    """
    if not claims:
        st.info("No claims were extracted from the project description.")
        return

    # Build a set of claim texts that are contradicted by a gap
    contradicted: set[str] = {g.get("claim", "") for g in gaps}

    rows_html = ""
    for item in claims:
        if isinstance(item, dict):
            text = _clean(item.get("claim", ""))
            area = _clean(item.get("area", ""))
            source = _clean(item.get("source", ""))
        else:
            # Fallback: treat plain string
            text = _clean(str(item))
            area = ""
            source = ""

        is_contradicted = text in contradicted
        badge = (
            '<span style="color:#B91C1C;font-size:12px;font-weight:600;'
            'margin-left:8px">contradicted by code</span>'
            if is_contradicted
            else ""
        )
        area_badge = (
            f'<span style="background:#F0FDFA;color:#0F766E;border-radius:99px;'
            f'padding:2px 8px;font-size:11px;font-weight:600;margin-left:6px">'
            f'{_html.escape(area)}</span>'
            if area
            else ""
        )
        quote_line = (
            f'<div style="color:#475569;font-size:12px;line-height:1.4;margin-top:4px">'
            f'"{_html.escape(source)}"</div>'
            if source
            else ""
        )

        rows_html += (
            f'<div class="claim-row">'
            f'<div style="display:flex;align-items:center;flex-wrap:wrap;gap:4px">'
            f'<span style="font-size:14px;line-height:1.5">{_html.escape(text)}</span>'
            f'{area_badge}{badge}'
            f'</div>'
            f'{quote_line}'
            f'</div>'
        )

    st.markdown(
        f'<div style="background:#fff;border:1px solid #E2E8F0;'
        f'border-radius:14px;padding:8px 20px">{rows_html}</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def render(report: dict) -> None:
    """Render the full report.

    Args:
        report: The dict produced by utils.report_builder.build_report().
    """
    summary = report.get("summary", {})
    area_scores = report.get("area_scores", {})
    gaps = report.get("gaps", [])
    findings = report.get("findings", [])
    claims = report.get("claims", [])
    metadata = report.get("metadata", {})
    tool_name = metadata.get("tool_name", "Your project")

    run = st.session_state.get("run_number", 1)
    snippet_index = _build_snippet_index(findings)

    # --- Title row + download buttons (flex-wrap so buttons never get cut) ---
    marks = dict(st.session_state)
    marks["run_number"] = run
    from utils.md_export import build_markdown  # noqa: PLC0415
    md_content = build_markdown(report, marks)

    st.markdown(
        f'<div style="display:flex;flex-wrap:wrap;align-items:flex-end;'
        f'justify-content:space-between;gap:12px;margin-bottom:12px">'
        f'<div>'
        f'<div style="color:#475569;font-size:13px;margin-bottom:2px">Report</div>'
        f'<div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;'
        f'font-size:32px;letter-spacing:-0.5px;line-height:1.1;color:#0F172A">'
        f'{_html.escape(tool_name)}</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    # Buttons below title in a row; use_container_width=False so they size to label
    btn_c1, btn_c2, btn_rest = st.columns([2, 2, 4])
    with btn_c1:
        st.download_button(
            label="Download Markdown",
            data=md_content.encode("utf-8"),
            file_name=_download_filename(tool_name),
            mime="text/markdown",
            use_container_width=True,
        )
    with btn_c2:
        from utils.pdf_export import build_pdf  # noqa: PLC0415
        pdf_slug = re.sub(r"[^a-z0-9]+", "-", tool_name.lower()).strip("-") or "report"
        pdf_filename = f"saydo-report-{pdf_slug}-{datetime.date.today().strftime('%Y-%m-%d')}.pdf"
        st.download_button(
            label="Download PDF",
            data=build_pdf(report, marks),
            file_name=pdf_filename,
            mime="application/pdf",
            use_container_width=True,
        )

    # --- Summary line -------------------------------------------------------
    st.info(_summary_line(summary))

    # --- Five coloured area boxes ------------------------------------------
    _render_tiles(area_scores, gaps)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # --- Tabs: Say vs Do gaps / Code findings / Claims found ---------------
    n_gaps = len(_merge_gaps(gaps))
    n_findings = len(findings)
    n_claims = len(claims)

    tab_gaps, tab_findings, tab_claims = st.tabs([
        f"Say vs Do gaps ({n_gaps})",
        f"Code findings ({n_findings})",
        f"Claims found ({n_claims})",
    ])

    with tab_gaps:
        _render_gaps_tab(gaps, snippet_index, run)

    with tab_findings:
        _render_findings_tab(findings, run)

    with tab_claims:
        _render_claims_tab(claims, gaps)
