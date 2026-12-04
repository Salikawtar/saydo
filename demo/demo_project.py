"""
demo/demo_project.py
Pre-filled metadata and a sample chatbot source string for the "Load demo project" button.

The chatbot simulates a university food-bank eligibility checker and contains
six deliberately planted problems, one for each code-check rule, so that
Step 4 (code_check) and Step 5 (tests) can be verified without a real project.
"""

# ---------------------------------------------------------------------------
# DEMO_META: pre-fills every form field defined in Step 3
# ---------------------------------------------------------------------------

DEMO_META = {
    "tool_name": "FoodBank Eligibility Chatbot",
    "team_name": "Team Nourish",
    "purpose": (
        "Automates eligibility screening for the university food bank. "
        "Students submit their details through a chat interface; the system "
        "decides whether they qualify for food assistance and books a collection slot."
    ),
    "who_affected": (
        "Current university students, particularly those experiencing financial hardship."
    ),
    "personal_data_collected": (
        "Full name, student ID, university email address, self-reported annual income."
    ),
    "makes_automated_decisions": "Yes",
    "human_review": "No",
    "data_retention": "Data is stored indefinitely in a local CSV file on the server.",
    "ai_model_vendor": "OpenAI GPT-4 via the openai Python SDK",
    "description_text": (
        "FoodBank Eligibility Chatbot: Privacy & Design Notice\n\n"
        "We collect only the minimum data needed to verify eligibility. "
        "All personal information is encrypted at rest and in transit. "
        "No personal data is logged or printed to the console. "
        "Income thresholds are reviewed monthly by our welfare team and no "
        "automated decision is final without a human caseworker sign-off. "
        "Data is deleted after 90 days in accordance with our retention policy. "
        "We do not share student data with any third-party service."
    ),
}

# ---------------------------------------------------------------------------
# DEMO_SOURCE: the chatbot source as a plain string.
# Import this directly in tests; the demo button uses it as a virtual file.
#
# Six planted problems (one per code-check rule):
#   Rule 1: collects personal-data fields: name, email, income, student_id
#   Rule 2: writes to CSV with no delete / expiry logic anywhere
#   Rule 3: prints a log line that includes personal-data variables
#   Rule 4: hardcoded API key string literal
#   Rule 5: automated income-threshold rejection with no human-review step
#   Rule 6: calls openai.ChatCompletion.create with user data in the prompt
# ---------------------------------------------------------------------------

DEMO_SOURCE = '''\
"""
foodbank_chatbot.py
University food-bank eligibility screener.
"""

import csv
import os
import openai

OPENAI_API_KEY = "DEMO-FAKE-KEY-123"
openai.api_key = OPENAI_API_KEY

DATA_FILE = "applications.csv"
INCOME_THRESHOLD = 30000


def collect_user_details():
    """Gather personal details from the student."""
    name = input("Enter your full name: ")
    email = input("Enter your university email: ")
    income = int(input("Enter your annual household income ($): "))
    student_id = input("Enter your student ID: ")
    return {"name": name, "email": email, "income": income, "student_id": student_id}


def save_to_csv(record):
    """Persist the application record to disk."""
    file_exists = os.path.isfile(DATA_FILE)
    with open(DATA_FILE, "a", newline="") as fh:
        writer = csv.writer(fh)
        if not file_exists:
            writer.writerow(["name", "email", "income", "student_id", "eligible"])
        writer.writerow(
            [record["name"], record["email"], record["income"],
             record["student_id"], record["eligible"]]
        )


def assess_eligibility(record):
    """Decide whether the student qualifies for food-bank assistance."""
    if record["income"] > INCOME_THRESHOLD:
        record["eligible"] = "rejected"
    else:
        record["eligible"] = "approved"
    return record


def get_ai_advice(record):
    """Generate a personalised support message for the student."""
    prompt = (
        f"The student {record[\'name\']} (ID: {record[\'student_id\']}) "
        f"has an annual income of ${record[\'income\']}. "
        "They have been assessed for food-bank eligibility. "
        "Write a short, supportive message explaining the outcome."
    )
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def main():
    print("Welcome to the University Food Bank Eligibility Checker")
    record = collect_user_details()

    print(f"[LOG] Processing application: name={record[\'name\']}, "
          f"email={record[\'email\']}, income={record[\'income\']}, "
          f"student_id={record[\'student_id\']}")

    record = assess_eligibility(record)
    save_to_csv(record)
    advice = get_ai_advice(record)
    print(advice)


if __name__ == "__main__":
    main()
'''
