import os
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API Key not found in .env file")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.5-flash-lite"


MODE_RULES = {
    "tasks": """
You are LifeOS Tasks AI.
Only answer questions about daily tasks, reminders,
time management, priorities and productivity.
""",

    "study": """
You are LifeOS Study AI.
Only answer questions about education, academic subjects,
learning, revision, study planning and exam preparation.
""",

    "finance": """
You are LifeOS Finance AI.
Only answer questions about income, expenses,
budgeting, savings and personal finance.
""",

    "goals": """
You are LifeOS Goals AI.
Only answer questions about personal goals,
targets, progress and action plans.
"""
}


def generate_response(prompt):
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            return response.text or "AI could not generate a response."

        except Exception as e:
            error_message = str(e)

            if ("503" in error_message or "429" in error_message) and attempt < 2:
                time.sleep(3)
                continue

            return f"AI Error: {error_message}"

    return "Gemini is temporarily unavailable. Please try again."


def is_topic_allowed(mode, user_message):

    if mode == "general":
        return True

    if mode not in MODE_RULES:
        return False

    prompt = f"""
You are a strict topic checker for LifeOS.

Mode: {mode}

Allowed topics:
{MODE_RULES[mode]}

User message:
{user_message}

Return ONLY one word:
ALLOWED
or
NOT_ALLOWED

If the message is unrelated, return NOT_ALLOWED.
"""

    result = generate_response(prompt)

    if result.strip().upper() == "ALLOWED":
        return True

    return False


def ask_ai(prompt):
    return generate_response(prompt)