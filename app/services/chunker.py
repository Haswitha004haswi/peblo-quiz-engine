import re


def chunk_text(text: str, size: int = 200) -> list[str]:
    """
    Split text into chunks by word count, respecting paragraph breaks.
    Returns list of chunk strings, each roughly `size` words.
    """
    # Split on paragraph breaks first to preserve context
    paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]

    chunks = []
    current_words = []

    for para in paragraphs:
        words = para.split()
        if len(current_words) + len(words) <= size:
            current_words.extend(words)
        else:
            if current_words:
                chunks.append(" ".join(current_words))
            current_words = words

    if current_words:
        chunks.append(" ".join(current_words))

    # Filter out tiny noise chunks
    return [c for c in chunks if len(c.split()) >= 10]


def detect_metadata(filename: str) -> tuple[int | None, str | None]:
    """Infer grade and subject from filename."""
    import re
    name = filename.lower()

    grade_match = re.search(r"grade\s*(\d+)", name)
    grade = int(grade_match.group(1)) if grade_match else None

    subjects = {"math": "Math", "science": "Science", "english": "English",
                "history": "History", "geography": "Geography"}
    subject = next((label for key, label in subjects.items() if key in name), None)

    return grade, subject


def detect_topic(text: str) -> str | None:
    """Try to pull a topic heading from the start of a chunk."""
    for line in text.splitlines():
        line = line.strip()
        if len(line) > 4 and line[0].isupper() and len(line) < 80:
            return line
    return None
