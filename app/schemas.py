from pydantic import BaseModel
from typing import Optional, List


class AnswerRequest(BaseModel):
    student_id: str
    question_id: str
    selected_answer: str


class GenerateQuizRequest(BaseModel):
    source_id: str
    questions_per_chunk: int = 3
    difficulty: str = "easy"
