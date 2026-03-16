# Peblo Quiz Engine

An AI-powered backend system that ingests educational PDFs, generates quiz questions using **Groq (LLaMA 3.3 70B)**, stores them in a SQLite database, and serves them through a REST API with adaptive difficulty based on student performance.

---

## Architecture

```
PDF Upload
    │
    ▼
┌──────────────────────┐
│  pdf_extractor.py    │  PyMuPDF → extract + clean text
└────────┬─────────────┘
         │
         ▼
┌──────────────────────┐
│  chunker.py          │  Split into 200-word chunks
│                      │  Detect grade + subject from filename
│                      │  Detect topic from chunk heading
└────────┬─────────────┘
         │
         ▼
┌──────────────────────┐
│  SQLite Database     │  5 tables:
│  (SQLAlchemy ORM)    │  documents, chunks, questions,
│                      │  student_answers, student_progress
└────────┬─────────────┘
         │
         ▼
┌──────────────────────┐
│  quiz_generator.py   │  Groq LLaMA 3.3 70B
│                      │  Generates MCQ / TrueFalse / FillBlank
│                      │  Validates + deduplicates questions
└────────┬─────────────┘
         │
         ▼
┌──────────────────────┐
│  FastAPI REST API    │  POST /ingest
│                      │  POST /generate-quiz
│                      │  GET  /quiz
│                      │  POST /submit-answer
│                      │  GET  /student/{id}/stats
└────────┬─────────────┘
         │
         ▼
┌──────────────────────┐
│  adaptive_engine.py  │  Promote after 3 correct in a row
│                      │  Demote after 2 wrong in a row
└──────────────────────┘
```

---

## Project Structure

```
peblo-simple/
├── app/
│   ├── main.py                  # FastAPI app, router registration, DB init
│   ├── database.py              # SQLAlchemy engine, SessionLocal, get_db
│   ├── models.py                # ORM models for all 5 tables
│   ├── schemas.py               # Pydantic request schemas
│   ├── routers/
│   │   ├── ingest.py            # POST /ingest
│   │   ├── quiz.py              # POST /generate-quiz, GET /quiz
│   │   └── student.py           # POST /submit-answer, GET /student/:id/stats
│   └── services/
│       ├── pdf_extractor.py     # PyMuPDF text extraction + cleaning
│       ├── chunker.py           # Chunking, metadata detection, topic detection
│       ├── quiz_generator.py    # Groq API call, validation, deduplication
│       └── adaptive_engine.py   # Streak-based difficulty adjustment
├── sample_outputs/
│   └── sample_outputs.json      # Example API responses + DB schema
├── run.py                       # Starts uvicorn server
├── requirements.txt
├── .env.example
└── README.md
```

---

## Database Schema

```
documents
─────────────────────────────
id           INTEGER  PK
source_id    STRING   unique
filename     STRING
grade        INTEGER
subject      STRING
total_chunks INTEGER

chunks
─────────────────────────────
id        INTEGER  PK
chunk_id  STRING   unique
source_id STRING
grade     INTEGER
subject   STRING
topic     STRING
text      TEXT

questions
─────────────────────────────
id              INTEGER  PK
question_id     STRING   unique
question        TEXT
type            STRING   (MCQ | TrueFalse | FillBlank)
options         TEXT     (JSON array, MCQ only)
answer          STRING
explanation     TEXT
difficulty      STRING   (easy | medium | hard)
subject         STRING
topic           STRING
grade           STRING
source_chunk_id STRING   → chunks.chunk_id

student_answers
─────────────────────────────
id                INTEGER  PK
student_id        STRING
question_id       STRING
selected_answer   STRING
is_correct        INTEGER  (1 = correct, 0 = wrong)
difficulty_before STRING
difficulty_after  STRING

student_progress
─────────────────────────────
id                 INTEGER  PK
student_id         STRING   unique
current_difficulty STRING
correct_streak     INTEGER
incorrect_streak   INTEGER
total_answered     INTEGER
total_correct      INTEGER
```

---

## Setup

### Prerequisites
- Python 3.11+
- Free Groq API key from https://console.groq.com

### 1. Clone the repository

```bash
git clone https://github.com/Haswitha004haswi/peblo-quiz-engine.git
cd peblo-quiz-engine
```

### 2. Install dependencies

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and set:
```
LLM_API_KEY=your_groq_api_key_here
DATABASE_URL=sqlite:///./quiz.db
```

### 4. Run the server

```bash
python run.py
```

Server runs at: **http://127.0.0.1:8000**  
Interactive Swagger docs: **http://127.0.0.1:8000/docs**

---

## API Endpoints

### POST /ingest
Upload a PDF. Extracts text, chunks it, detects grade + subject, stores to DB.

```bash
curl -X POST http://127.0.0.1:8000/ingest \
  -F "file=@peblo_pdf_grade1_math_numbers.pdf"
```

Response:
```json
{
  "source_id": "SRC_DD8AAC65",
  "filename": "peblo_pdf_grade1_math_numbers.pdf",
  "grade": 1,
  "subject": "Math",
  "total_chunks": 6,
  "chunks": [
    { "chunk_id": "SRC_DD8AAC65_CH_000", "topic": "Numbers and Counting" }
  ],
  "message": "Successfully ingested 'peblo_pdf_grade1_math_numbers.pdf' into 6 chunks."
}
```

---

### POST /generate-quiz
Generate MCQ, TrueFalse, and FillBlank questions from an ingested PDF using Groq.  
Questions are stored in DB with full traceability to their source chunk.

```bash
curl -X POST http://127.0.0.1:8000/generate-quiz \
  -H "Content-Type: application/json" \
  -d '{"source_id": "SRC_DD8AAC65", "questions_per_chunk": 3, "difficulty": "easy"}'
```

Response:
```json
{
  "source_id": "SRC_DD8AAC65",
  "questions_generated": 18,
  "questions_skipped_duplicate": 0,
  "message": "Generated 18 questions (0 duplicates skipped)."
}
```

---

### GET /quiz
Retrieve stored questions. Supports filters: `topic`, `difficulty`, `subject`, `grade`, `source_id`.

```bash
curl "http://127.0.0.1:8000/quiz?difficulty=easy&subject=Math"
```

Response:
```json
{
  "total": 18,
  "questions": [
    {
      "question_id": "Q_AB12CD34EF",
      "question": "How many sides does a triangle have?",
      "type": "MCQ",
      "options": ["2", "3", "4", "5"],
      "difficulty": "easy",
      "subject": "Math",
      "topic": "Shapes",
      "grade": "1",
      "source_chunk_id": "SRC_DD8AAC65_CH_000"
    }
  ]
}
```

---

### POST /submit-answer
Submit a student answer. Checks correctness and updates adaptive difficulty.

```bash
curl -X POST http://127.0.0.1:8000/submit-answer \
  -H "Content-Type: application/json" \
  -d '{"student_id": "S001", "question_id": "Q_AB12CD34EF", "selected_answer": "3"}'
```

Response:
```json
{
  "is_correct": true,
  "correct_answer": "3",
  "explanation": "A triangle is defined as a polygon with exactly three sides.",
  "difficulty_before": "easy",
  "difficulty_after": "easy",
  "message": "Correct! 🎉"
}
```

---

### GET /student/{student_id}/stats
View a student's accuracy, streaks, and current difficulty level.

```bash
curl "http://127.0.0.1:8000/student/S001/stats"
```

Response:
```json
{
  "student_id": "S001",
  "current_difficulty": "medium",
  "total_answered": 10,
  "total_correct": 8,
  "accuracy_pct": 80.0,
  "correct_streak": 1,
  "incorrect_streak": 0
}
```

---

## Adaptive Difficulty Algorithm

Implemented in `app/services/adaptive_engine.py`:

```
Student submits answer
        │
    is_correct?
   ┌────┴────┐
  YES        NO
   │          │
correct_   incorrect_
streak++   streak++
   │          │
streak≥3?  streak≥2?
   │          │
  YES        YES
   │          │
PROMOTE    DEMOTE
easy→medium  hard→medium
medium→hard  medium→easy
```

- Streaks reset to 0 after each difficulty change
- Each student has their own independent progress record in the database

---

## Optional Features Implemented

- ✅ **Duplicate detection** — MD5 fingerprint prevents same question being stored twice
- ✅ **Question validation** — checks MCQ has 4 options, answer is in options, FillBlank has `___`
- ✅ **Source traceability** — every question stores `source_chunk_id` linking back to the original chunk
- ✅ **Per-student progress** — streaks, accuracy %, difficulty history all persisted in DB
- ✅ **Auto metadata detection** — grade and subject inferred from PDF filename automatically

---

## Technology Stack

| Layer | Choice | Reason |
|---|---|---|
| Framework | FastAPI | Async-ready, auto Swagger UI at /docs |
| Database | SQLite + SQLAlchemy | Zero setup required for local dev |
| LLM | Groq / LLaMA 3.3 70B | Fast inference, generous free tier |
| PDF Extraction | PyMuPDF (fitz) | Accurate, handles multi-page PDFs |
| Validation | Pydantic v2 | Type-safe request/response models |

---

## .env.example

```
LLM_API_KEY=
DATABASE_URL=
```
