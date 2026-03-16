from fastapi import FastAPI
from .database import Base, engine
from .routers import ingest, quiz, student

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Peblo Quiz Engine")

app.include_router(ingest.router)
app.include_router(quiz.router)
app.include_router(student.router)
