# SayDo -- Responsible AI Check-up

SayDo is a single-page Streamlit app that lets student and volunteer teams
self-audit their AI projects against five responsible-AI areas: privacy,
fairness, transparency, accountability, and security. You paste your project
description, upload your Python source files, and the app checks whether your
code actually does what your policy claims. It produces a colour-coded
traffic-light report you can download as Markdown and hand to judges or mentors.

## The problem

Hackathon teams write nice descriptions ("we protect user data", "decisions
are always reviewed by a human") but rarely verify their code lives up to those
claims. SayDo closes that gap: it reads both the words and the code, then
surfaces every mismatch -- the "Say vs Do" gaps.

## How it works

1. **Code check** -- six pure-Python rules scan every uploaded `.py` file for
   personal data collection, data stored without deletion, secrets hardcoded in
   source, personal data printed to logs, automated decisions with no human
   review, and calls to outside AI or HTTP services.
2. **Policy check** -- the project description is sent to an AI model that
   extracts explicit responsible-AI claims and rates all five areas
   Green / Amber / Red with a one-sentence reason.
3. **Gap check** -- the AI compares the policy claims against the code findings
   and lists every contradiction: what the team said, what the code does, and a
   suggested fix.
4. **Report** -- a unified view shows five traffic-light tiles, a "Say vs Do"
   gaps panel (with checkboxes to mark items Fixed or N/A), all code findings
   with plain-language explanations and framework references, and download buttons for a Markdown or PDF report. A "How it works" page explains the three checks, the six rules and the colour rules.

## How IBM Bob was used

- **Plan mode** was used to design the full architecture before a single line of
  code was written. The step-by-step build plan (PLAN.md) was produced in a
  single Plan-mode session.
- **Agent mode** was used to implement each module in sequence: the demo
  project, the input form, the code-check rules, the AI adapter, the policy
  check, the gap check, the report builder, the report view, the Markdown
  export, and the main app wiring.
- Bob ran the pytest suite after each module was added, identified failing tests,
  and applied targeted fixes without touching unrelated code.

## Setup (Windows)

Run these commands once, in order, in PowerShell from the project root:

```powershell
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file from the template
copy .env.example .env
# Open .env in Notepad and fill in your OPENROUTER_API_KEY and MODEL_NAME

# 5. Run the app
streamlit run app.py

# 6. Run tests (no API key needed)
python -m pytest tests/
```

> If PowerShell blocks the activation script, run:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

The `.env.example` file shows the two keys you need:

```
OPENROUTER_API_KEY=your-key-here
MODEL_NAME=anthropic/claude-sonnet-5.5
```

Create an API key at <https://openrouter.ai> (a small paid credit is needed for Claude models).

## How to run the demo

1. Complete setup above and run `streamlit run app.py`.
2. Click **Load demo project** -- this fills every form field with a sample
   university food-bank eligibility chatbot that has six planted problems.
3. Click **Run checks** -- the app runs all three checks and shows the report.
4. Browse the traffic lights, gaps, and findings. Mark items Fixed or N/A, then
   click **Download report** to save the Markdown file.

## How to run the tests

```powershell
python -m pytest tests/
```

No API key is needed. The tests only exercise the pure-Python code-check rules.
All 31 tests should pass in a few seconds.

## Known limitations

- **Python only** -- the code-check rules only work on `.py` files.
- **Six simple rules** -- the scanner uses regex patterns; it can miss problems
  that require deeper program analysis.
- **Keyword-based review check** -- Rule 5 looks for words like "review" or
  "human" near a decision line; a team could satisfy it with a comment that does
  not reflect real oversight.
- **Fairness not measurable from code** -- the fairness area is rated by the AI
  from the description only; there is no code rule for it.
- **Data sent to an outside AI service** -- the policy check and gap check send
  your project description and code snippets to an AI model via OpenRouter.
  Do not upload code that contains real credentials or personal data.

## Next steps

- Add rules for JavaScript and TypeScript files.
- Add a Rule 7 for missing consent or opt-out mechanisms.
- Replace keyword-based fairness rating with a structured bias checklist.
- Add a shareable link so teams can send their report URL to judges.
- Support local AI models (Ollama) so no data leaves the machine.
