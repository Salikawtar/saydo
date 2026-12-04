"""
SayDo: Responsible AI Check-up
Streamlit entry point: page layout, session-state orchestration, and check runner.
"""

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="SayDo: Responsible AI Check-up",
    page_icon="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'><rect x='3' y='5' width='28' height='22' rx='7' fill='none' stroke='%230F766E' stroke-width='2.5'/><path d='M10 27 L8 34 L16 27' fill='none' stroke='%230F766E' stroke-width='2.5' stroke-linejoin='round'/><path d='M11 16 L15 20 L23 12' fill='none' stroke='%230F172A' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'/><circle cx='33' cy='9' r='4' fill='%23B45309'/></svg>",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Global CSS -- fonts, colours, sidebar width
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=JetBrains+Mono:wght@400&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', system-ui, sans-serif;
    color: #0F172A;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #EEF6F4 !important;
    border-right: 1px solid #D7E7E3 !important;
    min-width: 420px !important;
    max-width: 420px !important;
}
[data-testid="stSidebar"] > div:first-child {
    padding: 24px 22px 32px;
}

/* Headings use Space Grotesk */
h1, h2, h3, .saydo-heading {
    font-family: 'Space Grotesk', sans-serif !important;
    letter-spacing: -0.5px;
}

/* Code blocks use JetBrains Mono, wrap long lines */
code, pre, .stCode, [data-testid="stCode"] {
    font-family: 'JetBrains Mono', ui-monospace, monospace !important;
}
/* Wrap long lines inside code blocks so nothing overflows */
[data-testid="stCode"] pre,
.stCode pre,
div[data-testid="stCodeBlock"] pre {
    white-space: pre-wrap !important;
    word-break: break-all !important;
    overflow-x: hidden !important;
}

/* Primary buttons */
.stButton > button[kind="primary"] {
    background: #0F766E !important;
    color: #fff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    min-height: 44px !important;
}
.stButton > button[kind="primary"]:hover {
    background: #115E59 !important;
}

/* Secondary buttons */
.stButton > button[kind="secondary"] {
    background: #fff !important;
    color: #0F172A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    font-weight: 500 !important;
    min-height: 44px !important;
}
.stButton > button[kind="secondary"]:hover {
    background: #F1F5F9 !important;
}

/* Download button */
.stDownloadButton > button {
    background: #0F172A !important;
    color: #fff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    min-height: 44px !important;
}

/* Nav tab pills */
.saydo-nav {
    display: flex;
    gap: 6px;
    margin: 10px 0 14px;
}
.saydo-nav button {
    flex: 1;
    min-height: 40px;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    background: #fff;
    font-family: 'Inter', sans-serif;
    font-size: 13px;
    font-weight: 500;
    color: #475569;
    cursor: pointer;
    padding: 0 10px;
}
.saydo-nav button.on {
    background: #0F172A;
    color: #fff;
    border-color: #0F172A;
    font-weight: 600;
}

/* Eyebrow labels */
.eyebrow {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    color: #475569;
    margin: 16px 0 6px;
}

/* Area tiles */
.area-tile {
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 2px;
}

/* Muted text */
.muted { color: #475569; }

/* Gap cards */
.gap-card {
    background: #fff;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 12px;
}

/* What it says panel */
.says-panel {
    background: #F8FAFC;
    border-radius: 10px;
    padding: 14px;
    font-size: 15px;
    line-height: 1.5;
}

/* Remove default Streamlit padding in sidebar */
[data-testid="stSidebarContent"] {
    padding: 0 !important;
}

/* Keep main area white */
[data-testid="stAppViewContainer"] > section.main {
    background: #ffffff !important;
}

/* Tab buttons in report */
.tab-row {
    display: flex;
    gap: 4px;
    border-bottom: 1px solid #E2E8F0;
    margin-bottom: 16px;
    flex-wrap: wrap;
}
.tab-row button {
    min-height: 44px;
    padding: 0 16px;
    border: 0;
    border-bottom: 2px solid transparent;
    background: none;
    font-family: 'Inter', sans-serif;
    font-size: 14px;
    color: #475569;
    cursor: pointer;
}
.tab-row button.on {
    border-bottom-color: #0F766E;
    color: #0F172A;
    font-weight: 600;
}

/* Claims list */
.claim-row {
    padding: 12px 0;
    border-bottom: 1px solid #E2E8F0;
    font-size: 14px;
    line-height: 1.5;
}
.claim-row:last-child { border-bottom: 0; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session-state: navigation
# ---------------------------------------------------------------------------
if "nav_view" not in st.session_state:
    st.session_state["nav_view"] = "check"

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    from ui.input_form import render_sidebar
    render_sidebar()

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
view = st.session_state["nav_view"]

if view == "check":
    from ui.input_form import get_project_data
    project_data = get_project_data()

    # The "Run checks" button lives in the sidebar (input_form.py).
    # It sets run_requested=True and reruns; we pick that up here.
    run_clicked = st.session_state.pop("run_requested", False)

    if run_clicked:
        if not project_data.get("uploaded_files"):
            st.warning(
                "Please upload at least one Python source file "
                "(or click Load demo project) before running the checks."
            )
            st.stop()

        with st.spinner("Running code checks..."):
            from checks import code_check
            files_dict = {f["name"]: f["content"] for f in project_data["uploaded_files"]}
            code_findings = code_check.run(files_dict)

        ai_failed = False
        ai_error_msg = ""
        policy_result: dict = {}
        gap_result: dict = {}

        with st.spinner("Running policy check (AI)..."):
            try:
                from checks import policy_check
                policy_result = policy_check.run(
                    project_data.get("description_text", ""),
                    form_answers=project_data,
                )
            except Exception as exc:
                ai_failed = True
                ai_error_msg = str(exc)
                policy_result = {}

        if not ai_failed:
            with st.spinner("Running gap check (AI)..."):
                try:
                    from checks import gap_check
                    claims = policy_result.get("claims", [])
                    gap_result = gap_check.run(
                        claims,
                        code_findings,
                        form_answers=project_data,
                    )
                    if gap_result.get("error"):
                        ai_failed = True
                        ai_error_msg = gap_result["error"]
                except Exception as exc:
                    ai_failed = True
                    ai_error_msg = str(exc)
                    gap_result = {}

        with st.spinner("Building report..."):
            from utils import report_builder
            report = report_builder.build_report(
                policy_result if not ai_failed else {},
                code_findings,
                gap_result if not ai_failed else {},
                form_answers=project_data,
            )

        st.session_state["report"] = report
        st.session_state["ai_failed"] = ai_failed
        st.session_state["ai_error_msg"] = ai_error_msg
        st.session_state["run_number"] = st.session_state.get("run_number", 0) + 1
        st.rerun()

    # Show report or empty state
    if "report" in st.session_state:
        if st.session_state.get("ai_failed"):
            st.error(
                "The AI checks could not run. "
                "Traffic-light scores and gap analysis are unavailable. "
                "Code-check findings are shown below.\n\n"
                f"Details: {st.session_state.get('ai_error_msg', 'unknown error')}"
            )
        from ui import report_view
        report_view.render(st.session_state["report"])
    else:
        from ui.report_view import render_empty_state
        render_empty_state()

elif view == "how":
    from ui.how_it_works import render as render_how
    render_how()
