import uuid
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document, Chunk
from ..services.pdf_extractor import extract_text
from ..services.chunker import chunk_text, detect_metadata, detect_topic

router = APIRouter()


@router.post("/ingest")
def ingest(file: UploadFile = File(...), db: Session = Depends(get_db)):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    # ── Extract text ───────────────────────────────────────────────────────────
    try:
        text = extract_text(file.file)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"PDF extraction failed: {e}")

    if not text.strip():
        raise HTTPException(status_code=422, detail="No extractable text found in PDF.")

    # ── Detect grade + subject from filename ───────────────────────────────────
    grade, subject = detect_metadata(file.filename)

    # ── Chunk the text ─────────────────────────────────────────────────────────
    chunks = chunk_text(text)
    if not chunks:
        raise HTTPException(status_code=422, detail="Could not segment content into chunks.")

    # ── Store source document ──────────────────────────────────────────────────
    source_id = "SRC_" + uuid.uuid4().hex[:8].upper()

    doc = Document(
        source_id=source_id,
        filename=file.filename,
        grade=grade,
        subject=subject,
        total_chunks=len(chunks),
    )
    db.add(doc)
    db.flush()

    # ── Store chunks ───────────────────────────────────────────────────────────
    chunk_records = []
    for i, chunk_text_content in enumerate(chunks):
        chunk_id = f"{source_id}_CH_{str(i).zfill(3)}"
        topic = detect_topic(chunk_text_content)
        chunk_rec = Chunk(
            chunk_id=chunk_id,
            source_id=source_id,
            grade=grade,
            subject=subject,
            topic=topic,
            text=chunk_text_content,
        )
        db.add(chunk_rec)
        chunk_records.append({"chunk_id": chunk_id, "topic": topic})

    db.commit()

    return {
        "source_id": source_id,
        "filename": file.filename,
        "grade": grade,
        "subject": subject,
        "total_chunks": len(chunks),
        "chunks": chunk_records,
        "message": f"Successfully ingested '{file.filename}' into {len(chunks)} chunks.",
    }
