from sqlalchemy import Column, Integer, String, Text
from .database import Base


class Document(Base):
    __tablename__ = "documents"

    id          = Column(Integer, primary_key=True, index=True)
    source_id   = Column(String, unique=True, index=True)
    filename    = Column(String)
    grade       = Column(Integer, nullable=True)
    subject     = Column(String, nullable=True)
    total_chunks = Column(Integer, default=0)


class Chunk(Base):
    __tablename__ = "chunks"

    id        = Column(Integer, primary_key=True, index=True)
    chunk_id  = Column(String, unique=True, index=True)
    source_id = Column(String, index=True)
    grade     = Column(Integer, nullable=True)
    subject   = Column(String, nullable=True)
    topic     = Column(String, nullable=True)
    text      = Column(Text)


class Question(Base):
    __tablename__ = "questions"

    id            = Column(Integer, primary_key=True, index=True)
    question_id   = Column(String, unique=True, index=True)
    question      = Column(Text)
    type          = Column(String)          # MCQ | TrueFalse | FillBlank
    options       = Column(Text, nullable=True)   # JSON string for MCQ
    answer        = Column(String)
    explanation   = Column(Text, nullable=True)
    difficulty    = Column(String, default="easy")
    subject       = Column(String, nullable=True)
    topic         = Column(String, nullable=True)
    grade         = Column(String, nullable=True)
    source_chunk_id = Column(String)        # FK → chunks.chunk_id


class StudentAnswer(Base):
    __tablename__ = "student_answers"

    id              = Column(Integer, primary_key=True, index=True)
    student_id      = Column(String, index=True)
    question_id     = Column(String)
    selected_answer = Column(String)
    is_correct      = Column(Integer)       # 1 = correct, 0 = wrong
    difficulty_before = Column(String)
    difficulty_after  = Column(String)


class StudentProgress(Base):
    __tablename__ = "student_progress"

    id                 = Column(Integer, primary_key=True, index=True)
    student_id         = Column(String, unique=True, index=True)
    current_difficulty = Column(String, default="easy")
    correct_streak     = Column(Integer, default=0)
    incorrect_streak   = Column(Integer, default=0)
    total_answered     = Column(Integer, default=0)
    total_correct      = Column(Integer, default=0)
