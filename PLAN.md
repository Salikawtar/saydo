# SayDo: Responsible AI Check-up: Build Plan

## Overview

**Goal:** A single-page Streamlit app that lets student/volunteer teams self-audit their AI projects
against five responsible-AI areas (privacy, fairness, transparency, accountability, security).

**Approach:**
1. User fills a short project form, pastes their project description / privacy notice, and uploads one or more `.py` files.
2. Three independent checks run: a Policy check (AI), a Code check (pure Python rules), and a Gap check (AI).
3. Results are shown as one unified report with traffic-light scores, "Say vs Do" gaps, plain-language explanations, suggested fixes, and a Markdown download button.
4. No database, no login, no server: everything lives in one Streamlit session.

**Confirmed decisions:**
- Multiple `.py` files uploaded individually via Streamlit's multi-file uploader.
- Fixed/NA marks are session-only (Streamlit `session_state`).
- Markdown download includes fixed/NA marks as they stand at download time.
- AI calls go through OpenRouter using the `openai` Python package; all calls live in one adapter file.
- API key and model name come from `.env` only; `.env` is in `.gitignore`.
- A "Load demo project" button pre-fills everything with a sample university food-bank chatbot that has planted problems.
- Each code finding is enriched by the AI with a one-sentence plain-language explanation, a suggested fix, and the matching item from Canada's Algorithmic Impact Assessment (AIA) or the NIST AI RMF.
- Final traffic-light colour for each area is computed by `report_builder.py` by combining the AI policy rating with any code findings and gaps that touch that area.

---

## Folder Structure

```
saydo/                        ← project root (also the GitHub repo root)
├── app.py                    ← Streamlit entry point; page layout and navigation only
├── checks/
│   ├── __init__.py           ← empty, makes checks a package
│   ├── policy_check.py       ← AI: extract claims, rate 5 areas, return structured result
│   ├── code_check.py         ← Pure-Python: 6 rule-based scans, return findings with file+line
│   └── gap_check.py          ← AI: compare policy claims vs code findings, list mismatches
├── ui/
│   ├── __init__.py           ← empty
│   ├── input_form.py         ← Streamlit widgets for the project form + file upload
│   └── report_view.py        ← Streamlit widgets that render the unified report
├── utils/
│   ├── __init__.py           ← empty
│   ├── ai_adapter.py         ← single place for all OpenRouter/Claude calls
│   ├── report_builder.py     ← assembles the final report dict; computes combined traffic-light colours
│   └── md_export.py          ← turns the report dict into a Markdown string for download
├── demo/
│   └── demo_project.py       ← DEMO_META dict + demo chatbot source string with planted problems
├── tests/
│   └── test_code_check.py    ← runs all 6 rules on the demo file; asserts each finds ≥ 1 issue
├── .env.example              ← template: OPENROUTER_API_KEY=... and MODEL_NAME=...
├── .gitignore                ← includes .env
├── requirements.txt          ← streamlit, openai, python-dotenv
└── README.md                 ← setup instructions for Windows
```

**File jobs (one line each):**

| File | Job |
|---|---|
| `app.py` | Streamlit page shell: loads `.env`, wires input → checks → report, holds `session_state` |
| `checks/policy_check.py` | Sends description text to AI; returns claims list + scores for 5 areas |
| `checks/code_check.py` | Runs 6 regex rules on uploaded `.py` files; returns findings with file, line, snippet |
| `checks/gap_check.py` | Sends claims + findings to AI; returns list of Say-vs-Do mismatches |
| `ui/input_form.py` | Renders all project form fields and returns filled-in values |
| `ui/report_view.py` | Renders traffic lights, gaps panel, findings list, download button |
| `utils/ai_adapter.py` | Wraps OpenRouter calls; one `ask(system, user)` function used by all AI checks |
| `utils/report_builder.py` | Merges policy/code/gap outputs; downgrades area colours based on findings and gaps |
| `utils/md_export.py` | Converts `report` dict + session fixed/NA marks to a Markdown string |
| `demo/demo_project.py` | `DEMO_META` dict + `DEMO_SOURCE` string; the demo chatbot with 6 planted problems |
| `tests/test_code_check.py` | Pytest file: runs each rule against `DEMO_SOURCE`; checks ≥ 1 finding per rule |
| `.env.example` | Tells users which keys to set without exposing real values |
| `requirements.txt` | Pinned dependencies |
| `README.md` | Windows setup walkthrough |

---

## Data Flow

```
User fills form (ui/input_form.py)
        │
        ▼
  app.py holds session_state:
    project_meta, description_text, uploaded_files
        │
        ├─── checks/policy_check.py ──► utils/ai_adapter.py ──► OpenRouter/Claude
        │          returns: { claims[], area_scores{ privacy:{color,reason}, ... } }
        │
        ├─── checks/code_check.py   (no AI)
        │          returns: { findings[{rule, file, line, snippet}] }
        │                           │
        │                           ▼
        │                  gap_check enrichment via AI:
        │                  each finding gains {explanation, fix, framework_ref}
        │
        └─── checks/gap_check.py ───► utils/ai_adapter.py ──► OpenRouter/Claude
                   returns: { gaps[{claim, finding_rule, explanation, suggested_fix}] }
                        │
                        ▼
            utils/report_builder.py
              1. merges all three outputs
              2. for each area: starts with policy color, then
                 downgrades to Amber if any finding maps to that area,
                 downgrades to Red if any gap maps to that area
              assembles: report{ metadata, area_scores, gaps, findings }
                        │
                        ▼
            ui/report_view.py
              displays traffic lights, gaps, findings (with AI enrichment)
              user marks findings fixed/NA → stored in session_state
                        │
                        ▼
            utils/md_export.py
              generates Markdown string → st.download_button
```

---

## Windows Setup Commands

Run these once, in order, in PowerShell from the project root:

```powershell
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file from the template
copy .env.example .env
# Then open .env in Notepad and fill in your OPENROUTER_API_KEY and MODEL_NAME

# 5. Run the app
streamlit run app.py

# 6. Run tests (no AI key needed)
python -m pytest tests/
```

> If PowerShell blocks the activation script, run:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

---

## Build Steps

Each step below is one focused feature. Hand them one at a time.

### Step 1: Project scaffold and config
**Intent:** Create the folder structure, empty `__init__.py` files, `requirements.txt`, `.env.example`, `.gitignore`, and a stub `README.md`. Nothing runs yet, but `streamlit run app.py` opens a blank page.
**Outcomes:** Repo is cloneable; a reviewer can set up the environment and see a blank Streamlit page with no errors.
**Status:** [x] done

---

### Step 2: Demo project (`demo/demo_project.py`)
**Intent:** Write the sample university food-bank eligibility chatbot. It must contain all 6 planted problems so the code-check tests and the demo button work from this point forward. Also define `DEMO_META`, a dict with pre-filled values for every form field, and `DEMO_SOURCE`, the chatbot source as a plain string (so the test file can import it without the Streamlit file-uploader).

The chatbot must include:
1. Collect `name`, `email`, `income`, `student_id` from the user.
2. Save those fields to a CSV file; no deletion or expiry logic anywhere.
3. `print()` a log line that includes personal-data variables.
4. A hardcoded `OPENAI_API_KEY = "sk-..."` string literal.
5. An income threshold rule (`if income < 30000: reject`) with no human-review step.
6. A call to the OpenAI Python SDK (`openai.ChatCompletion.create(...)`) that passes user data in the prompt.

`DEMO_META` must supply values for all form fields defined in Step 3 (tool name, purpose, who it affects, what personal data it collects, makes decisions about people, human review, data retention, AI model/vendor, description text).

**Outcomes:** `from demo.demo_project import DEMO_META, DEMO_SOURCE` works. `DEMO_SOURCE` is a string of valid Python that contains all 6 planted problems.
**Status:** [x] done

---

### Step 3: Input form (`ui/input_form.py` + stub in `app.py`)
**Intent:** Build the project form with these fields:
- Tool name
- Team name
- Purpose (what does the tool do?)
- Who it affects (which people or groups?)
- What personal data it collects (free text)
- Does it make automated decisions about people? (Yes / No)
- Is there a human review step? (Yes / No)
- How long is data kept? (free text)
- Which AI model or vendor does it use? (free text)
- Project description / privacy notice (large text area)
- Upload `.py` files (multi-file uploader)

Add a "Load demo project" button that fills all fields from `DEMO_META` and sets a `DEMO_SOURCE` string as the uploaded file content (so no actual file upload is needed for the demo).

**Outcomes:** User can fill the form and upload files; demo button fills everything. No checks run yet.
**Status:** [x] done

---

### Step 4: Code check (`checks/code_check.py`)
**Intent:** Implement the 6 pure-Python rules. Each rule scans the text of each file and returns findings `{rule, file, line, snippet}`. All matching uses whole-word or field-name patterns to avoid false positives (e.g. "filename" must not trigger Rule 1).

The 6 rules:

**Rule 1: Personal data collected**
Match variable assignments or dict/function-call keys whose name is (whole word, case-insensitive): `email`, `name`, `phone`, `address`, `dob`, `date_of_birth`, `ssn`, `sin`, `postcode`, `zipcode`, `income`, `salary`, `student_id`. Use a word-boundary regex so `filename` or `username` are not flagged unless the whole token matches one of the listed terms.

**Rule 2: Data stored with no deletion**
Flag any file that calls a write/insert function (`csv.writer`, `.writerow(`, `.to_csv(`, `open(` with mode `"w"` or `"a"`, `INSERT INTO`, `db.execute`) and contains no corresponding delete/expiry call (`DELETE`, `.remove(`, `expiry`, `retention`, `purge`) anywhere in the same file.

**Rule 3: Personal data in logs**
Flag lines that call `print(`, `logging.`, or `logger.` where the argument string or the variable passed contains any personal-data keyword from Rule 1's list.

**Rule 4: Secrets in code**
Flag lines where a variable whose name contains `api_key`, `password`, `secret`, `token`, or `private_key` is assigned a non-empty string literal (not a variable reference).

**Rule 5: Automatic decisions with no human review**
Flag lines that call `predict(`, `classify(`, `score(` **or** that assign / return a value using the words `approve`, `reject`, `eligible`, `denied`, where there is no call to `input(`, and no word `review`, `approve`, `human`, or `manual` within 10 lines above or below.

**Rule 6: Data sent to outside services**
Flag lines that call `requests.`, `httpx.`, `urllib`, `aiohttp.`, `openai.`, `anthropic.`, or `google.generativeai` and are not inside a block that only uses `localhost` or `127.0.0.1`.

**Outcomes:** `code_check.run(files_dict)` returns a list of findings. Importable and testable without Streamlit.
**Status:** [x] done

---

### Step 5: Tests (`tests/test_code_check.py`)
**Intent:** A simple pytest file that imports `DEMO_SOURCE` from `demo.demo_project` and `run` from `checks.code_check`, then asserts that each of the 6 rules produces at least one finding when run against the demo file. No mocking, no AI calls needed.
**Outcomes:** `python -m pytest tests/` passes with 6 green tests. If any rule produces zero findings, the test fails and tells the developer which rule to fix.
**Status:** [x] done

---

### Step 6: AI adapter (`utils/ai_adapter.py`)
**Intent:** Create the single file that wraps all OpenRouter calls. Expose one function `ask(system_prompt, user_prompt) -> str`. Load `OPENROUTER_API_KEY` and `MODEL_NAME` from `.env`. Show a Streamlit `st.info` notice once per session before the first AI call ("Your text and code will be sent to an external AI service via OpenRouter").
**Outcomes:** Calling `ai_adapter.ask(...)` returns a string response from Claude. The notice appears exactly once per session.
**Status:** [x] done

---

### Step 7: Policy check (`checks/policy_check.py`)
**Intent:** Send the project description / privacy notice to the AI. Ask it to: (a) list the team's explicit claims about privacy, fairness, transparency, accountability, and security; (b) rate each of the 5 areas Red / Amber / Green with a one-sentence reason. Return a structured dict `{ claims: [], area_scores: { privacy: {color, reason}, ... } }`. Parse the AI's response as JSON.
**Outcomes:** `policy_check.run(description_text)` returns a filled dict.
**Status:** [x] done

---

### Step 8: Gap check (`checks/gap_check.py`)
**Intent:** Send the claims list (from policy check) and the findings list (from code check) to the AI. Ask it to: (a) identify every mismatch where a claim is contradicted or unsupported by code evidence; (b) for each code finding, produce a one-sentence plain-language explanation, a suggested fix, and the most relevant item from Canada's Algorithmic Impact Assessment or the NIST AI RMF. Return two lists: `gaps` `[{claim, finding_rule, explanation, suggested_fix}]` and enriched `findings` `[{...original fields, explanation, fix, framework_ref}]`. Parse as JSON.
**Outcomes:** `gap_check.run(claims, findings)` returns a dict with both lists populated.
**Status:** [x] done

---

### Step 9: Report builder (`utils/report_builder.py`)
**Intent:** `build_report(policy_result, code_result, gap_result, meta)` merges all three outputs into one `report` dict. It also computes the final traffic-light colour for each area using this rule: start with the AI's policy colour; downgrade to Amber if any code finding maps to that area; downgrade to Red if any gap maps to that area. The area-to-finding mapping is: privacy ↔ Rules 1, 2, 3, 6; security ↔ Rules 3, 4; accountability ↔ Rule 5; fairness ↔ no code rules (rated from policy check only); transparency ↔ Rule 6.
**Outcomes:** Given mock inputs, `build_report(...)` returns a well-shaped dict with keys `metadata`, `area_scores`, `gaps`, `findings`.
**Status:** [x] done

---

### Step 10: Report view (`ui/report_view.py`)
**Intent:** Render the report. Show: (1) five coloured traffic-light tiles (one per area) with the reason; (2) "Say vs Do" gaps panel, where each gap shows the claim, the code finding, the explanation, the fix, and a checkbox to mark it Fixed or N/A; (3) all code-check findings in a collapsible section showing file, line, snippet, plain-language explanation, suggested fix, and framework reference; (4) overall summary sentence. Store Fixed/NA marks in `session_state`.
**Outcomes:** Given a mock report dict in `app.py`, the full report page renders correctly and checkboxes update session_state.
**Status:** [x] done

---

### Step 11: Markdown export (`utils/md_export.py`)
**Intent:** `build_markdown(report, marks)` converts the report dict and the session fixed/NA marks into a Markdown string. Include: project metadata table, traffic-light table, Say-vs-Do gaps section (with fixed/NA status), all code findings (with explanation, fix, framework ref, and fixed/NA status), and a footer with the app name and date.
**Outcomes:** `st.download_button` in the report view delivers a `.md` file with the full report including fixed/NA marks.
**Status:** [x] done

---

### Step 12: Wire everything in `app.py`
**Intent:** Connect input form → run checks → build report → show report view. Add a "Run checks" button. Show a spinner while checks run. Handle the case where the AI is unavailable gracefully (show an error message, still display the code-check results). Guard against running checks when no files are uploaded.
**Outcomes:** End-to-end flow works: fill form (or click demo) → click Run → see full report → download Markdown.
**Status:** [x] done

---

### Step 13: Polish and README
**Intent:** Final pass: check every file is under ~300 lines, add docstrings to public functions, verify `.env` is in `.gitignore`, write `README.md` with Windows setup commands, a screenshot placeholder, and a one-paragraph "What this is" section aimed at hackathon judges.
**Outcomes:** Repo is presentable for a public GitHub submission. `streamlit run app.py` works from a fresh clone following the README. `python -m pytest tests/` passes without an API key.
**Status:** [x] done

---

### Step 14: Design update
**Intent:** Restyle the Streamlit app to match the approved prototype design (saydo-prototype-A-final.html). No changes to checks or report logic.

Changes made:
- `app.py`: Added global CSS for fonts (Inter, Space Grotesk, JetBrains Mono), sidebar colours (#EEF6F4 background, #D7E7E3 border), teal buttons (#0F766E). The sidebar is wired to `ui/input_form.render_sidebar()`. Navigation (`nav_view` session state) controls whether "Check a project" or "How it works" is shown. The main area shows an empty-state card before the first run, then the report.
- `ui/input_form.py`: Rewrote to expose `render_sidebar()` (logo + wordmark + nav + form) and `get_project_data()`. Main form questions (tool name, personal data, decisions, review) are always visible; secondary questions (team, purpose, who it affects, retention, vendor) are behind an expander. Kept `render()` alias for backwards compatibility.
- `ui/report_view.py`: Added `render_empty_state()`. Report now shows: "Report" eyebrow + Space Grotesk title + "Download Markdown" and disabled "Download PDF" buttons; five coloured area boxes (teal/amber/red/green/grey palette from the design); tabs "Say vs Do gaps / Code findings / Claims found". Gaps show "What it says" and "What the code does" side by side, then why it matters, the fix, the framework reference, and the status radio. No em dashes.
- `ui/how_it_works.py`: New file. Full "How it works" view with 3-step tabs, 6 code rules with examples, colour-decision cards, trust accordions, limitations, and "Built with IBM Bob" card. No em dashes.
- `utils/report_builder.py`: Added `claims` list to the returned report dict (sourced from `policy_result["claims"]`).

**Outcomes:** App matches the approved prototype design. All existing tests pass unchanged.
**Status:** [x] done

---

### Step 15: PDF export
**Intent:** Add a working "Download PDF" button alongside the existing Markdown button. PDF bytes are generated by `utils/pdf_export.py` using fpdf2 (Helvetica/Courier only). The PDF includes a header, project-details table, five coloured area boxes (soft fill + border, colour name in small text for B&W printing), Say vs Do gaps, and code findings. All non-Latin-1 characters (curly quotes, middle dot, em dash, etc.) are replaced with ASCII equivalents before rendering. The Markdown traffic-light table now shows coloured dot emojis before each colour word (🔴 Red, 🟡 Amber, 🟢 Green, ⚪ Grey). Every page has a footer with the generation date and AI-review notice.

Changes made:
- `requirements.txt`: added `fpdf2>=2.7.9`.
- `utils/pdf_export.py`: new file; `build_pdf(report, marks) -> bytes`.
- `ui/report_view.py`: replaced the disabled "Download PDF" `st.button` with a working `st.download_button` that calls `build_pdf`.
- `utils/md_export.py`: `_COLOUR_SYMBOL` entries now include the emoji dot prefix.
- `tests/test_pdf_export.py`: 8 tests (PDF magic bytes, empty report, curly quotes, em dash, middle dot, no-gaps, no-findings).
- `tests/test_md_export.py`: updated `test_traffic_light_colours_present` to assert the full dot+word strings.

**Outcomes:** `python -m pytest tests/` passes 79/79. Download PDF button is live.
**Status:** [x] done

---

*End of plan.*
