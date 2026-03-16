from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Question, StudentAnswer, StudentProgress
from ..schemas import AnswerRequest
from ..services.adaptive_engine import adjust_difficulty

router = APIRouter()


# ── POST /submit-answer ───────────────────────────────────────────────────────

@router.post("/submit-answer")
def submit_answer(data: AnswerRequest, db: Session = Depends(get_db)):
    """
    Evaluate a student's answer and update their adaptive difficulty profile.
    """
    # Load question
    question = db.query(Question).filter(Question.question_id == data.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail=f"Question '{data.question_id}' not found.")

    is_correct = data.selected_answer.strip().lower() == question.answer.strip().lower()

    # Load or create student progress
    progress = db.query(StudentProgress).filter(
        StudentProgress.student_id == data.student_id
    ).first()

    if not progress:
        progress = StudentProgress(student_id=data.student_id)
        db.add(progress)
        db.flush()

    difficulty_before = progress.current_difficulty

    # Run adaptive engine
    next_diff, new_correct_streak, new_incorrect_streak = adjust_difficulty(
        current=progress.current_difficulty,
        is_correct=is_correct,
        correct_streak=progress.correct_streak,
        incorrect_streak=progress.incorrect_streak,
    )

    # Update progress
    progress.current_difficulty = next_diff
    progress.correct_streak     = new_correct_streak
    progress.incorrect_streak   = new_incorrect_streak
    progress.total_answered     = (progress.total_answered or 0) + 1
    progress.total_correct      = (progress.total_correct or 0) + (1 if is_correct else 0)

    # Save answer record
    ans = StudentAnswer(
        student_id=data.student_id,
        question_id=data.question_id,
        selected_answer=data.selected_answer,
        is_correct=1 if is_correct else 0,
        difficulty_before=difficulty_before,
        difficulty_after=next_diff,
    )
    db.add(ans)
    db.commit()

    message = "Correct! 🎉" if is_correct else "Incorrect. Keep practising!"
    if next_diff != difficulty_before:
        direction = "increased" if next_diff > difficulty_before else "decreased"
        message += f" Difficulty {direction} to '{next_diff}'."

    return {
        "is_correct":        is_correct,
        "correct_answer":    question.answer,
        "explanation":       question.explanation,
        "difficulty_before": difficulty_before,
        "difficulty_after":  next_diff,
        "message":           message,
    }


# ── GET /student/{student_id}/stats ──────────────────────────────────────────

@router.get("/student/{student_id}/stats")
def get_stats(student_id: str, db: Session = Depends(get_db)):
    """
    Return a student's performance snapshot: accuracy, streaks, current difficulty.
    """
    progress = db.query(StudentProgress).filter(
        StudentProgress.student_id == student_id
    ).first()

    if not progress:
        raise HTTPException(status_code=404, detail=f"No data for student '{student_id}'.")

    total   = progress.total_answered or 0
    correct = progress.total_correct  or 0
    accuracy = round((correct / total) * 100, 1) if total > 0 else 0.0

    return {
        "student_id":          student_id,
        "current_difficulty":  progress.current_difficulty,
        "total_answered":      total,
        "total_correct":       correct,
        "accuracy_pct":        accuracy,
        "correct_streak":      progress.correct_streak,
        "incorrect_streak":    progress.incorrect_streak,
    }
