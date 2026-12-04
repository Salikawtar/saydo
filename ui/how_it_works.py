"""
ui/how_it_works.py
Renders the "How it works" view in the main area.
Content mirrors the approved design in saydo-prototype-A-final.html.
"""

import html as _html

import streamlit as st


def render() -> None:
    """Render the full How it works page."""

    # --- Hero section -------------------------------------------------------
    st.markdown(
        '<div style="font-size:11px;font-weight:600;letter-spacing:.6px;'
        'text-transform:uppercase;color:#475569;margin-bottom:8px">'
        "HOW IT WORKS</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<h1 style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;'
        'font-size:40px;letter-spacing:-1px;line-height:1.08;margin:0 0 12px">'
        'SayDo compares what you '
        '<span style="color:#0F766E">say</span> with what your code '
        '<span style="color:#0F766E">does</span>.'
        '</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:16px;line-height:1.6;color:#475569;'
        'max-width:720px;margin:0 0 16px">'
        "Student and volunteer teams often write a privacy notice with good intentions, "
        "then build the tool fast. The notice says one thing, the code does another, "
        "and nobody checks. SayDo does that check in about a minute and shows each "
        "gap with the line of code and a fix."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:32px">'
        '<span style="background:#F0FDFA;color:#0F766E;border-radius:99px;'
        'padding:3px 12px;font-size:12px;font-weight:600">'
        "For student and volunteer teams</span>"
        '<span style="background:#F0FDFA;color:#0F766E;border-radius:99px;'
        'padding:3px 12px;font-size:12px;font-weight:600">'
        "Python projects</span>"
        '<span style="background:#F0FDFA;color:#0F766E;border-radius:99px;'
        'padding:3px 12px;font-size:12px;font-weight:600">'
        "About 1 minute</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- Three checks -------------------------------------------------------
    st.markdown(
        '<h2 style="font-family:\'Space Grotesk\',sans-serif;font-size:28px;'
        'letter-spacing:-0.5px;margin:0 0 6px">Three checks, one report</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:16px;color:#475569;margin:0 0 16px">'
        "Click each step to see what happens inside.</p>",
        unsafe_allow_html=True,
    )

    steps = [
        {
            "key": "step_say",
            "n": "1 · SAY",
            "t": "Policy check",
            "s": "Uses AI",
            "d": (
                "<b>What goes in:</b> your form answers and your privacy notice or "
                "project description.<br><br>"
                "<b>What happens:</b> Claude reads the text and lists each promise "
                "your team makes, with the exact quote it came from. For example: "
                "<i>\"Data is deleted after 90 days.\"</i> It also gives a first "
                "rating for privacy, fairness, transparency, accountability and "
                "security.<br><br>"
                "<b>Why the exact quote matters:</b> you can see where each promise "
                "came from, which makes it hard for the AI to invent one."
            ),
        },
        {
            "key": "step_do",
            "n": "2 · DO",
            "t": "Code check",
            "s": "No AI",
            "d": (
                "<b>What goes in:</b> your Python files.<br><br>"
                "<b>What happens:</b> 6 rules scan each line and report what the code "
                "really does, with the file and line number. For example: "
                "<code>record[\"eligible\"] = \"rejected\"</code> on line 42 is an "
                "automatic decision with no human review.<br><br>"
                "<b>Why no AI here:</b> rules give the same answer every time and can "
                "be tested. SayDo has automated tests that prove each rule works."
            ),
        },
        {
            "key": "step_gap",
            "n": "3 · GAP",
            "t": "Gap check",
            "s": "Uses AI, checked by code",
            "d": (
                "<b>What goes in:</b> the promises from step 1 and the findings from "
                "step 2.<br><br>"
                "<b>What happens:</b> Claude compares them and lists every place where "
                "a promise is contradicted by the code, with an explanation and a fix. "
                "For example: the notice says <i>\"a caseworker signs off every "
                "decision\"</i>, but line 42 rejects students automatically.<br><br>"
                "<b>The safety check:</b> any gap that does not point to a real code "
                "finding is removed."
            ),
        },
    ]

    # Seed the selected step (card 0 is selected by default)
    if "hiw_step" not in st.session_state:
        st.session_state["hiw_step"] = 0

    def _select_step(idx: int) -> None:
        st.session_state["hiw_step"] = idx

    # CSS: section wrapper bg + card containers + invisible overlay buttons
    st.markdown(
        """<style>
        /* Section wrapper */
        .st-key-steps_section {
            background: #F8FAFC;
            border-radius: 14px;
            padding: 24px 24px 20px;
        }
        /* Card container: positioned so children can be absolute */
        .st-key-step_card_0,
        .st-key-step_card_1,
        .st-key-step_card_2 {
            position: relative !important;
        }
        /* Every wrapper div between the card container and the button element:
           position:absolute + inset:0 so they fill the card area.
           Streamlit nests: .st-key-step_card_N > div > div[data-testid="stButton"] */
        .st-key-step_card_0 > div,
        .st-key-step_card_1 > div,
        .st-key-step_card_2 > div {
            position: static !important;  /* first child: the markdown HTML card — keep normal flow */
        }
        /* Only the stButton wrapper and its parent need to be absolute */
        .st-key-step_card_0 > div:last-child,
        .st-key-step_card_1 > div:last-child,
        .st-key-step_card_2 > div:last-child {
            position: absolute !important;
            inset: 0 !important;
            margin: 0 !important;
            z-index: 2 !important;
        }
        .st-key-step_card_0 [data-testid="stButton"],
        .st-key-step_card_1 [data-testid="stButton"],
        .st-key-step_card_2 [data-testid="stButton"] {
            position: absolute !important;
            inset: 0 !important;
            margin: 0 !important;
            z-index: 2 !important;
        }
        /* The button itself */
        .st-key-step_card_0 button,
        .st-key-step_card_1 button,
        .st-key-step_card_2 button {
            position: absolute !important;
            inset: 0 !important;
            width: 100% !important;
            height: 100% !important;
            min-height: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
            opacity: 0 !important;
            cursor: pointer !important;
            border-radius: 12px !important;
            z-index: 2 !important;
        }
        /* Visible focus ring for keyboard users */
        .st-key-step_card_0 button:focus-visible,
        .st-key-step_card_1 button:focus-visible,
        .st-key-step_card_2 button:focus-visible {
            outline: 2px solid #0F766E !important;
            outline-offset: 2px !important;
            opacity: 1 !important;
            background: transparent !important;
        }
        </style>""",
        unsafe_allow_html=True,
    )

    with st.container(key="steps_section"):
        # Three card-buttons side by side
        card_cols = st.columns(3)
        for i, (col, step) in enumerate(zip(card_cols, steps)):
            is_selected = st.session_state["hiw_step"] == i
            border_col = "#0F766E" if is_selected else "#E2E8F0"
            bg_col = "#F0FDFA" if is_selected else "#FFFFFF"
            outline = "box-shadow:0 0 0 3px #CCFBF1;" if is_selected else ""
            with col:
                with st.container(key=f"step_card_{i}"):
                    # Visible card HTML
                    st.markdown(
                        f'<div style="background:{bg_col};border:2px solid {border_col};'
                        f'border-radius:12px;padding:16px 14px 14px;{outline}'
                        f'pointer-events:none">'
                        f'<div style="font-size:11px;font-weight:700;color:#0F766E;'
                        f'letter-spacing:.5px;margin-bottom:6px">'
                        f'{_html.escape(step["n"])}</div>'
                        f'<div style="font-family:\'Space Grotesk\',sans-serif;'
                        f'font-weight:700;font-size:17px;color:#0F172A;margin-bottom:4px">'
                        f'{_html.escape(step["t"])}</div>'
                        f'<div style="font-size:13px;color:#475569">'
                        f'{_html.escape(step["s"])}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    # Invisible overlay button.
                    # on_click fires before the script re-runs, so hiw_step is
                    # already updated when the cards are drawn on the next run.
                    st.button(
                        step["t"],
                        key=f"hiw_btn_{i}",
                        use_container_width=True,
                        on_click=_select_step,
                        args=(i,),
                    )

        # Detail box for the selected step
        selected = steps[st.session_state["hiw_step"]]
        st.markdown(
            f'<div style="background:#FFFFFF;border:1px solid #E2E8F0;'
            f'border-radius:12px;padding:20px 24px;'
            f'margin-top:12px;font-size:15px;line-height:1.65">'
            f'{selected["d"]}'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)

    # --- Six code rules -----------------------------------------------------
    st.markdown(
        '<h2 style="font-family:\'Space Grotesk\',sans-serif;font-size:28px;'
        'letter-spacing:-0.5px;margin:0 0 6px">The 6 code rules</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:16px;color:#475569;margin:0 0 16px">'
        "These rules are plain Python, with no AI, so the same code always gives "
        "the same result.</p>",
        unsafe_allow_html=True,
    )

    rules = [
        {
            "id": "R1",
            "t": "Personal data collected",
            "w": "Finds fields like name, email, address, income, student ID or date of birth.",
            "ex": 'email = input("Enter your university email: ")',
            "why": "Collecting personal data is not wrong, but each field must be needed and protected.",
        },
        {
            "id": "R2",
            "t": "Data stored with no deletion",
            "w": "Finds data written to a file or database when nothing in the code ever deletes it.",
            "ex": 'with open(DATA_FILE, "a", newline="") as fh:',
            "why": 'If nothing deletes the data, a promise like "deleted after 90 days" cannot be true.',
        },
        {
            "id": "R3",
            "t": "Personal data in logs",
            "w": "Finds print or logging lines that include personal data.",
            "ex": "print(f\"[LOG] Processing: name={record['name']}\")",
            "why": "Logs are often kept and shared, so personal data in them leaks easily.",
        },
        {
            "id": "R4",
            "t": "Secrets in code",
            "w": "Finds passwords and API keys written directly in the code.",
            "ex": 'OPENAI_API_KEY = "DEMO-FAKE-KEY-123"',
            "why": "Anyone who sees the code, for example on GitHub, can use the key.",
        },
        {
            "id": "R5",
            "t": "Automatic decision, no human review",
            "w": "Finds lines that approve, reject or deny people when no review step is nearby.",
            "ex": 'record["eligible"] = "rejected"',
            "why": "People affected by an automatic decision should be able to have a person review it.",
        },
        {
            "id": "R6",
            "t": "Data sent to outside services",
            "w": "Finds calls to web services and AI services such as OpenAI or Anthropic.",
            "ex": "response = openai.ChatCompletion.create(",
            "why": "Sending user data to a third party must be disclosed, and often needs an agreement.",
        },
    ]

    for rule in rules:
        with st.expander(f"{rule['id']} - {rule['t']}"):
            st.markdown(
                f'<p style="margin:0 0 10px">{_html.escape(rule["w"])}</p>'
                f'<div style="font-size:11px;font-weight:600;letter-spacing:.6px;'
                f'text-transform:uppercase;color:#475569;margin-bottom:6px">'
                f"EXAMPLE IT CATCHES</div>",
                unsafe_allow_html=True,
            )
            st.code(rule["ex"], language="python")
            st.markdown(
                f'<p style="margin:10px 0 0"><b>Why it matters:</b> '
                f'{_html.escape(rule["why"])}</p>',
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)

    # --- How the colours are decided ----------------------------------------
    st.markdown(
        '<h2 style="font-family:\'Space Grotesk\',sans-serif;font-size:28px;'
        'letter-spacing:-0.5px;margin:0 0 6px">How the colours are decided</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:16px;color:#475569;margin:0 0 16px">'
        "Each of the 5 areas gets a colour. You always see the reason next to it.</p>",
        unsafe_allow_html=True,
    )

    colour_cols = st.columns(4)
    colours = [
        {
            "bg": "#FEF2F2", "bd": "#FECACA", "fg": "#B91C1C",
            "label": "Red",
            "desc": "At least one Say vs Do gap in this area: a promise the code breaks.",
        },
        {
            "bg": "#FFFBEB", "bd": "#FDE68A", "fg": "#B45309",
            "label": "Amber",
            "desc": "A code issue in this area, or the policy check found a weakness, but no broken promise.",
        },
        {
            "bg": "#F0FDF4", "bd": "#BBF7D0", "fg": "#15803D",
            "label": "Green",
            "desc": "The policy check found no problem and the code shows no issue in this area.",
        },
        {
            "bg": "#F3F4F6", "bd": "#D1D5DB", "fg": "#374151",
            "label": "Grey",
            "desc": "Not assessed, for example when the AI answer could not be read. SayDo never guesses a colour.",
        },
    ]
    for col, c in zip(colour_cols, colours):
        with col:
            st.markdown(
                f'<div style="background:{c["bg"]};border:1px solid {c["bd"]};'
                f'border-radius:12px;padding:16px">'
                f'<div style="font-weight:700;color:{c["fg"]}">{c["label"]}</div>'
                f'<div style="font-size:14px;line-height:1.5;margin-top:6px">'
                f'{_html.escape(c["desc"])}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    with st.expander("Which rules count for which area?"):
        st.markdown("""
| Area | Code rules that count |
|---|---|
| Privacy | R1 personal data, R2 no deletion, R3 data in logs, R6 outside services |
| Security | R3 data in logs, R4 secrets in code |
| Accountability | R5 automatic decisions with no human review |
| Transparency | R6 data sent to outside services |
| Fairness | None. Code checks cannot measure fairness, so this colour comes from the policy check only. |
""")

    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)

    # --- Why you can trust the results -------------------------------------
    st.markdown(
        '<h2 style="font-family:\'Space Grotesk\',sans-serif;font-size:28px;'
        'letter-spacing:-0.5px;margin:0 0 6px">Why you can trust the results</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:16px;color:#475569;margin:0 0 16px">'
        "AI is useful for reading text, but it can make mistakes. SayDo is built "
        "so that every result points to real evidence.</p>",
        unsafe_allow_html=True,
    )

    trust_items = [
        (
            "Rules find the evidence, AI only explains",
            "The 6 code rules find the file and line. The AI reads your notice, "
            "quotes each promise, compares, and explains in plain words. "
            "It never decides on its own that a line of code exists.",
        ),
        (
            "Made-up evidence is thrown away",
            "After the AI answers, SayDo checks every gap against the real list of "
            "code findings. If the AI names a rule or line number that the code check "
            "did not find, that gap is removed before you see it.",
        ),
        (
            "Framework references come from a fixed table",
            "Each finding links to the NIST AI Risk Management Framework, "
            "Canada's Privacy Act and the Directive on Automated Decision-Making. "
            "These references are set in the code for each rule, not written by "
            "the AI, so they cannot be invented.",
        ),
        (
            "You stay in control",
            "Mark each item Open, Fixed or Not applicable. Your choices appear in "
            "the downloaded report, so there is a record of what a person decided.",
        ),
        (
            "What happens to your data",
            "Your form answers, notice and code are sent to an outside AI service "
            "(Claude, through OpenRouter) to run the checks. SayDo itself stores "
            "nothing: there is no database and no login, and everything is gone when "
            "you close the tab. Please do not upload real personal data or secrets.",
        ),
    ]
    for title, body in trust_items:
        with st.expander(title):
            st.markdown(
                f'<div style="font-size:14px;line-height:1.6">'
                f'{_html.escape(body)}</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)

    # --- Limitations -------------------------------------------------------
    st.markdown(
        '<h2 style="font-family:\'Space Grotesk\',sans-serif;font-size:28px;'
        'letter-spacing:-0.5px;margin:0 0 6px">Limitations</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="font-size:16px;color:#475569;margin:0 0 16px">'
        "SayDo is a prototype. Knowing its limits helps you use it well.</p>",
        unsafe_allow_html=True,
    )
    st.markdown("""
- Checks Python files only.
- Uses 6 simple rules, so it can miss problems that do not match them.
- The human review rule looks for keywords. A comment like "a caseworker must confirm" can switch it off even if no real review step exists.
- Fairness and bias cannot be measured from code. That needs testing with real outcomes.
- The AI can misread a notice. Always check the results before acting on them.
""")

    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)

    # --- Built with IBM Bob card -------------------------------------------
    st.markdown(
        '<div style="background:#0F172A;border-radius:14px;padding:22px;'
        'display:flex;flex-wrap:wrap;gap:16px;align-items:center;'
        'justify-content:space-between;margin-bottom:40px">'
        '<div style="flex:1 1 320px">'
        '<div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;'
        'font-size:20px;color:#fff">Built with IBM Bob</div>'
        '<div style="font-size:14px;line-height:1.55;color:#CBD5E1;margin-top:6px">'
        "SayDo was planned in Bob's Plan mode and built step by step in Agent mode, "
        "with 71 automated tests that Bob wrote, ran and used to fix bugs."
        "</div>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )
