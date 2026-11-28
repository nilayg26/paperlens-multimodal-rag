"""
Papers Router.
Handles PDF upload, listing papers, fetching paper details + extracted assets, and deletion.
"""

import shutil
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database.connection import get_db
from app.database.models import Paper
from app.schemas.paper import PaperDetailOut, PaperSummaryOut
from app.services.ingestion_pipeline import run_ingestion_pipeline
from app.services.vector_store import delete_paper_vectors

router = APIRouter(prefix="/api/papers", tags=["Papers"])


@router.post("/upload", response_model=PaperSummaryOut)
async def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload a research paper PDF.
    Saves the file locally, creates a MySQL record, and triggers async ingestion
    in the background so the UI responds immediately.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    # Create a Paper row first so we get its auto-incremented ID
    clean_title = Path(file.filename).stem.replace("_", " ").replace("-", " ").strip()
    paper = Paper(
        title=clean_title or file.filename,
        filename=file.filename,
        file_path="",
        status="processing",
        status_message="Saved PDF, queued for parsing...",
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)

    # Save PDF under storage/pdfs/<paper_id>_<filename>
    saved_name = f"{paper.id}_{file.filename}"
    dest_path = settings.pdf_dir / saved_name
    with dest_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    paper.file_path = str(dest_path)
    db.commit()
    db.refresh(paper)

    # Kick off multimodal ingestion in the background
    background_tasks.add_task(run_ingestion_pipeline, paper.id)
    return paper


@router.get("", response_model=list[PaperSummaryOut])
def list_papers(db: Session = Depends(get_db)):
    """Return all uploaded papers ordered from newest to oldest."""
    return db.query(Paper).order_by(Paper.created_at.desc()).all()


@router.get("/{paper_id}", response_model=PaperDetailOut)
def get_paper_detail(paper_id: int, db: Session = Depends(get_db)):
    """Return a single paper's metadata, auto-generated brief, and extracted figures/tables."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found.")

    pdf_filename = Path(paper.file_path).name
    return PaperDetailOut(
        id=paper.id,
        title=paper.title,
        filename=paper.filename,
        status=paper.status,
        status_message=paper.status_message,
        created_at=paper.created_at,
        pdf_url=f"/static/pdfs/{pdf_filename}",
        brief_json=paper.brief_json,
        assets=paper.assets,
    )


@router.delete("/{paper_id}")
def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    """Delete a paper from MySQL, ChromaDB, and local disk storage."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found.")

    # 1. Remove vectors from ChromaDB
    try:
        delete_paper_vectors(paper_id)
    except Exception:
        pass  # Continue cleanup even if no vectors were indexed yet

    # 2. Remove local PDF and extracted asset folder
    pdf_path = Path(paper.file_path)
    if pdf_path.exists():
        pdf_path.unlink()

    assets_folder = settings.assets_dir / str(paper_id)
    if assets_folder.exists():
        shutil.rmtree(assets_folder, ignore_errors=True)

    # 3. Delete MySQL record (cascades to PaperAsset and ChatMessage)
    db.delete(paper)
    db.commit()
    return {"deleted": True, "paper_id": paper_id}
