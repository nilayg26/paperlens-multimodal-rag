"""
Pydantic schemas for request validation and clean JSON API responses.
"""

from datetime import datetime
from pydantic import BaseModel


class PaperAssetOut(BaseModel):
    id: int
    asset_type: str
    page_number: int | None = None
    image_url: str | None = None
    image_path: str | None = None
    html_content: str | None = None
    summary: str | None = None

    model_config = {"from_attributes": True}


class PaperSummaryOut(BaseModel):
    id: int
    title: str
    filename: str
    status: str
    status_message: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PaperDetailOut(PaperSummaryOut):
    pdf_url: str
    brief_json: dict | None = None
    assets: list[PaperAssetOut] = []


class ChatRequest(BaseModel):
    question: str
    # Optional: when user clicks "Ask about this figure" in the gallery
    asset_id: int | None = None


class ChatMessageOut(BaseModel):
    id: int
    paper_id: int
    role: str
    content: str
    sources_json: list | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
