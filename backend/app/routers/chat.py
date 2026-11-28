"""
Chat Router.
Handles Q&A and chat history retrieval for a specific research paper.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import ChatMessage, Paper, PaperAsset
from app.schemas.paper import ChatMessageOut, ChatRequest
from app.services.rag_pipeline import ask_paper_question

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.get("/{paper_id}", response_model=list[ChatMessageOut])
def get_chat_history(paper_id: int, db: Session = Depends(get_db)):
    """Fetch all saved chat messages for a paper in chronological order."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found.")

    return (
        db.query(ChatMessage)
        .filter(ChatMessage.paper_id == paper_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


@router.post("/{paper_id}", response_model=ChatMessageOut)
def ask_question(paper_id: int, payload: ChatRequest, db: Session = Depends(get_db)):
    """Ask a multimodal question about a processed research paper."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found.")
    if paper.status != "ready":
        raise HTTPException(
            status_code=400,
            detail=f"Paper is not ready yet (current status: {paper.status}).",
        )

    asset_image_path = None
    if payload.asset_id:
        asset = (
            db.query(PaperAsset)
            .filter(PaperAsset.id == payload.asset_id, PaperAsset.paper_id == paper_id)
            .first()
        )
        if asset and asset.image_path:
            asset_image_path = asset.image_path

    return ask_paper_question(
        db=db,
        paper_id=paper_id,
        question=payload.question,
        asset_image_path=asset_image_path,
    )
