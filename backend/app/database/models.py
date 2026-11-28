"""
SQLAlchemy ORM models for MySQL.
Defines three core tables:
1. Paper       - Metadata, ingestion status, and auto-generated paper brief.
2. PaperAsset  - Extracted tables (HTML) and figures (PNG paths) from each paper.
3. ChatMessage - Persistent Q&A history per paper with source references.
"""

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


def _utcnow() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class Paper(Base):
    """Represents an uploaded research paper PDF and its processing state."""

    __tablename__ = "papers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)

    # Ingestion lifecycle: "processing" -> "ready" (or "failed")
    status: Mapped[str] = mapped_column(String(32), default="processing", nullable=False)
    status_message: Mapped[str] = mapped_column(String(255), default="Queued for processing")

    # Structured JSON summary generated once ingestion completes:
    # { problem, method, key_results, limitations, tldr }
    brief_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    # Relationships (cascade delete cleans up assets and chats when a paper is deleted)
    assets: Mapped[list["PaperAsset"]] = relationship(
        back_populates="paper", cascade="all, delete-orphan"
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="paper", cascade="all, delete-orphan"
    )


class PaperAsset(Base):
    """Represents an extracted visual figure (PNG) or table (HTML) from a paper."""

    __tablename__ = "paper_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    paper_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # "image" or "table"
    asset_type: Mapped[str] = mapped_column(String(32), nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Relative URL path for frontend rendering (e.g. "/static/assets/1/fig_1.png")
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Local disk path used by backend multimodal LLM when answering questions
    image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Raw HTML string when asset_type == "table"
    html_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Gemini-generated description used for search & gallery captions
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    paper: Mapped["Paper"] = relationship(back_populates="assets")


class ChatMessage(Base):
    """Stores user questions and grounded AI answers for a specific paper."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    paper_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # "user" or "assistant"
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # List of source citations/snippets used to generate an assistant reply
    sources_json: Mapped[list | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    paper: Mapped["Paper"] = relationship(back_populates="messages")
