import uuid
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document, Chunk, Question
from ..schemas import GenerateQuizRequest
from ..services.quiz_generator import generate_questions, _fingerprint

router = APIRouter()


# ── POST /generate-quiz ───────────────────────────────────────────────────────

@router.post("/generate-quiz")
def generate_quiz(body: GenerateQuizRequest, db: Session = Depends(get_db)):
    """
    Generate quiz questions from a previously ingested PDF.
    All questions are stored in the DB with traceability to their source chunk.
    """
    # Verify source exists
    doc = db.query(Document).filter(Document.source_id == body.source_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Source '{body.source_id}' not found.")

    chunks = db.query(Chunk).filter(Chunk.source_id == body.source_id).all()
    if not chunks:
        raise HTTPException(status_code=404, detail="No chunks found for this source.")

    # Load existing question fingerprints to avoid duplicates
    existing = db.query(Question.question).filter(
        Question.source_chunk_id.like(f"{body.source_id}%")
    ).all()
    seen = {_fingerprint(q[0]) for q in existing}

    total_generated = 0
    total_skipped = 0

    for chunk in chunks:
        questions, skipped = generate_questions(
            text=chunk.text,
            grade=chunk.grade,
            subject=chunk.subject,
            difficulty=body.difficulty,
            n=body.questions_per_chunk,
            seen=seen,
        )
        total_skipped += skipped

        for q in questions:
            question_id = "Q_" + uuid.uuid4().hex[:10].upper()
            record = Question(
                question_id=question_id,
                question=q["question"],
                type=q["type"],
                options=json.dumps(q.get("options")) if q.get("options") else None,
                answer=q["answer"],
                explanation=q.get("explanation"),
                difficulty=q.get("difficulty", body.difficulty),
                subject=chunk.subject,
                topic=q.get("topic") or chunk.topic,
                grade=str(chunk.grade) if chunk.grade else None,
                source_chunk_id=chunk.chunk_id,
            )
            db.add(record)
            total_generated += 1

    db.commit()

    return {
        "source_id": body.source_id,
        "questions_generated": total_generated,
        "questions_skipped_duplicate": total_skipped,
        "message": f"Generated {total_generated} questions ({total_skipped} duplicates skipped).",
    }


# ── GET /quiz ─────────────────────────────────────────────────────────────────

@router.get("/quiz")
def get_quiz(
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    subject: Optional[str] = None,
    grade: Optional[int] = None,
    source_id: Optional[str] = None,
    limit: int = 10,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """
    Return stored quiz questions with optional filters.
    Every question includes source_chunk_id for full traceability.
    """
    query = db.query(Question)

    if topic:
        query = query.filter(Question.topic.ilike(f"%{topic}%"))
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if subject:
        query = query.filter(Question.subject.ilike(f"%{subject}%"))
    if grade:
        query = query.filter(Question.grade == str(grade))
    if source_id:
        query = query.join(Chunk, Question.source_chunk_id == Chunk.chunk_id)\
                     .filter(Chunk.source_id == source_id)

    total = query.count()
    records = query.offset(offset).limit(limit).all()

    questions_out = []
    for r in records:
        questions_out.append({
            "question_id":     r.question_id,
            "question":        r.question,
            "type":            r.type,
            "options":         json.loads(r.options) if r.options else None,
            "difficulty":      r.difficulty,
            "subject":         r.subject,
            "topic":           r.topic,
            "grade":           r.grade,
            "source_chunk_id": r.source_chunk_id,
        })

    return {
        "total": total,
        "questions": questions_out,
    }
