import os
import json
import hashlib
import logging
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are an expert K-12 educational content developer.
Generate quiz questions ONLY from the provided text.
Return ONLY valid JSON — no markdown, no extra text."""

PROMPT_TEMPLATE = """Generate {n} quiz questions from the text below.
Grade: {grade} | Subject: {subject} | Difficulty: {difficulty}

TEXT:
\"\"\"{text}\"\"\"

Return a JSON array of exactly {n} objects. Each must have:
- "question": string
- "type": "MCQ", "TrueFalse", or "FillBlank"
- "options": array of 4 strings (MCQ only, else null)
- "answer": correct answer string
- "explanation": one sentence why this is correct
- "difficulty": "{difficulty}"
- "topic": short topic label (max 4 words)

MCQ: answer must be one of the 4 options.
TrueFalse: answer must be exactly "True" or "False".
FillBlank: question must contain ___ and answer fills it.
"""


def _fingerprint(text: str) -> str:
    return hashlib.md5(" ".join(text.lower().split()).encode()).hexdigest()


def _validate(q: dict) -> bool:
    if not {"question", "type", "answer", "difficulty"}.issubset(q):
        return False
    if q["type"] == "MCQ":
        if not isinstance(q.get("options"), list) or len(q["options"]) != 4:
            return False
        if q["answer"] not in q["options"]:
            return False
    if q["type"] == "TrueFalse" and q["answer"] not in ("True", "False"):
        return False
    if q["type"] == "FillBlank" and "___" not in q.get("question", ""):
        return False
    return True


def generate_questions(
    text: str,
    grade=None,
    subject=None,
    difficulty: str = "easy",
    n: int = 3,
    seen: set = None,
) -> tuple[list[dict], int]:
    """
    Call Groq to generate questions. Returns (valid_questions, skipped_duplicates).
    """
    if seen is None:
        seen = set()

    prompt = PROMPT_TEMPLATE.format(
        n=n, grade=grade or "general", subject=subject or "general",
        difficulty=difficulty, text=text[:1500]
    )

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            max_tokens=2048,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
        )
        raw = response.choices[0].message.content.strip()

        # Strip markdown fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]

        questions = json.loads(raw)

    except json.JSONDecodeError as e:
        logger.error("JSON parse error: %s", e)
        return [], 0
    except Exception as e:
        logger.error("Groq error: %s", e)
        return [], 0

    valid, skipped = [], 0
    for q in questions:
        if not _validate(q):
            continue
        fp = _fingerprint(q["question"])
        if fp in seen:
            skipped += 1
            continue
        seen.add(fp)
        valid.append(q)

    return valid, skipped
