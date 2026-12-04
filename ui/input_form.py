"""
ui/input_form.py
Renders the sidebar: logo, nav, description, and the project form.
Exposes render_sidebar() (called inside st.sidebar) and get_project_data().
"""

import html as _html

import streamlit as st

from demo.demo_project import DEMO_META, DEMO_SOURCE

# Keys used in session_state for every form field.
_FIELD_KEYS = [
    "tool_name",
    "team_name",
    "purpose",
    "who_affected",
    "personal_data_collected",
    "makes_automated_decisions",
    "human_review",
    "data_retention",
    "ai_model_vendor",
    "description_text",
]

_DEFAULTS = {
    "tool_name": "",
    "team_name": "",
    "purpose": "",
    "who_affected": "",
    "personal_data_collected": "",
    "makes_automated_decisions": "No",
    "human_review": "No",
    "data_retention": "",
    "ai_model_vendor": "",
    "description_text": "",
    "uploaded_files": [],
}

# SVG logo from the approved design
_LOGO_SVG = (
    '<svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true">'
    '<rect x="3" y="5" width="28" height="22" rx="7" fill="none" '
    'stroke="#0F766E" stroke-width="2.5"/>'
    '<path d="M10 27 L8 34 L16 27" fill="none" stroke="#0F766E" '
    'stroke-width="2.5" stroke-linejoin="round"/>'
    '<path d="M11 16 L15 20 L23 12" fill="none" stroke="#0F172A" '
    'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="33" cy="9" r="4" fill="#B45309"/>'
    '</svg>'
)


def _init_state() -> None:
    """Seed session_state keys that have not been set yet."""
    for key, default in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default


def _load_demo() -> None:
    """Fill all session_state fields from DEMO_META and inject DEMO_SOURCE."""
    for key in _FIELD_KEYS:
        if key in DEMO_META:
            st.session_state[key] = DEMO_META[key]
    st.session_state["uploaded_files"] = [
        {"name": "foodbank_chatbot.py", "content": DEMO_SOURCE}
    ]


def _nav_button(label: str, view: str) -> None:
    """Render a nav button that sets nav_view in session_state."""
    current = st.session_state.get("nav_view", "check")
    if st.button(
        label,
        key=f"nav_{view}",
        type="primary" if current == view else "secondary",
        use_container_width=True,
    ):
        st.session_state["nav_view"] = view
        st.rerun()


def render_sidebar() -> None:
    """Render the full sidebar: logo, nav, description, and form."""
    _init_state()

    # --- Logo + wordmark ---------------------------------------------------
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px">'
        f'{_LOGO_SVG}'
        f'<span style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;'
        f'font-size:26px;letter-spacing:-0.5px">Say'
        f'<span style="color:#0F766E">Do</span></span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # --- Nav ---------------------------------------------------------------
    col_a, col_b = st.columns(2)
    with col_a:
        _nav_button("Check a project", "check")
    with col_b:
        _nav_button("How it works", "how")

    # --- Short description -------------------------------------------------
    st.markdown(
        '<p style="color:#475569;font-size:14px;line-height:1.5;margin:4px 0 0">'
        "A responsible AI check-up for student and volunteer teams. "
        "SayDo compares what your project <b style=\"color:#0F172A\">says</b> "
        "with what your code <b style=\"color:#0F172A\">does</b>, "
        "and shows every gap with a fix."
        "</p>",
        unsafe_allow_html=True,
    )

    # Only show the form when in "check" view
    if st.session_state.get("nav_view", "check") != "check":
        return

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # --- Load demo ---------------------------------------------------------
    if st.button("Load demo project", type="secondary", use_container_width=True):
        _load_demo()
        st.rerun()

    # --- Section 1: Your project -------------------------------------------
    st.markdown('<div class="eyebrow">1. Your project</div>', unsafe_allow_html=True)

    st.text_input("Tool name", key="tool_name", label_visibility="visible")
    st.text_input("Personal data it collects", key="personal_data_collected")
    st.selectbox(
        "Makes automated decisions about people?",
        options=["No", "Yes"],
        key="makes_automated_decisions",
    )
    st.selectbox(
        "Is there a human review step?",
        options=["Yes", "No"],
        key="human_review",
    )

    with st.expander("More questions (purpose, who it affects, retention, vendor)"):
        st.text_input("Team name", key="team_name")
        st.text_area("Purpose (what does the tool do?)", key="purpose", height=70)
        st.text_input("Who it affects (which people or groups?)", key="who_affected")
        st.text_input("How long is data kept?", key="data_retention")
        st.text_input("Which AI model or vendor does it use?", key="ai_model_vendor")

    # --- Section 2: What you promise ---------------------------------------
    st.markdown('<div class="eyebrow">2. What you promise</div>', unsafe_allow_html=True)
    st.text_area(
        "Privacy notice or project description",
        key="description_text",
        height=160,
    )

    # --- Section 3: Your code ----------------------------------------------
    st.markdown('<div class="eyebrow">3. Your code</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader(
        "Upload .py files",
        type=["py"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )
    if uploaded:
        st.session_state["uploaded_files"] = [
            {"name": f.name, "content": f.read().decode("utf-8", errors="replace")}
            for f in uploaded
        ]

    if st.session_state["uploaded_files"]:
        names = [_html.escape(f["name"]) for f in st.session_state["uploaded_files"]]
        st.markdown(
            f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:12px;'
            f'color:#0F172A;margin-top:4px">'
            + "<br>".join(names)
            + "</div>",
            unsafe_allow_html=True,
        )
    else:
        st.caption("No files loaded. Click Load demo project or choose .py files above.")

    # --- Run checks button + data notice at the bottom of the sidebar ------
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    if st.button("Run checks", type="primary", use_container_width=True, key="sidebar_run"):
        st.session_state["run_requested"] = True
        st.rerun()

    st.markdown(
        '<p style="color:#475569;font-size:12px;line-height:1.5;margin:8px 0 0">'
        "Your text and code are sent to an outside AI service (Claude, via OpenRouter). "
        "Do not upload real personal data or secrets."
        "</p>",
        unsafe_allow_html=True,
    )


def get_project_data() -> dict:
    """Return the current form values from session_state."""
    _init_state()
    return {key: st.session_state[key] for key in _FIELD_KEYS + ["uploaded_files"]}


# Keep the old render() name working so any direct callers still work.
def render() -> dict:
    """Legacy entry point kept for backwards compatibility."""
    return get_project_data()
