"""
RAG Retrieval & Generation Pipeline.
Handles user questions by:
1. Searching ChromaDB for the top-k matching chunks of the active paper.
2. Extracting linked raw HTML tables and PNG figure paths from chunk metadata.
3. Passing text + tables + images to Gemini Vision for a grounded answer.
4. Saving the conversation turn in MySQL (`ChatMessage`).
"""

from pathlib import Path
from sqlalchemy.orm import Session

from app.database.models import ChatMessage
from app.services.multimodal_llm import answer_multimodal_question
from app.services.vector_store import (
    deserialize_list_metadata,
    query_paper_chunks,
)


def ask_paper_question(
    db: Session,
    paper_id: int,
    question: str,
    asset_image_path: str | None = None,
) -> ChatMessage:
    """
    Run multimodal RAG for a user question and persist both user & assistant messages.
    If `asset_image_path` is provided (e.g. user clicked "Ask AI about this figure"),
    that specific image is prioritized in the Gemini Vision prompt.
    """
    # 1. Save the user's question in MySQL
    user_msg = ChatMessage(paper_id=paper_id, role="user", content=question)
    db.add(user_msg)
    db.commit()

    # 2. Load recent chat history for conversational context
    previous_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.paper_id == paper_id, ChatMessage.id < user_msg.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in previous_messages]

    # 3. Retrieve relevant chunks from ChromaDB
    retrieved_docs = query_paper_chunks(paper_id=paper_id, query=question, k=5)

    text_contexts: list[str] = []
    html_tables: list[str] = []
    image_paths: list[str] = []
    sources: list[dict] = []

    if asset_image_path and Path(asset_image_path).exists():
        image_paths.append(asset_image_path)

    for doc in retrieved_docs:
        page_num = doc.metadata.get("page_number", 0)
        text_contexts.append(f"[Page {page_num}] {doc.page_content}")

        # Collect raw HTML tables and PNG paths stored during ingestion
        for tbl in deserialize_list_metadata(doc.metadata.get("tables_html")):
            if tbl not in html_tables:
                html_tables.append(tbl)

        for img_p in deserialize_list_metadata(doc.metadata.get("image_paths")):
            if img_p not in image_paths:
                image_paths.append(img_p)

        sources.append(
            {
                "page_number": page_num,
                "snippet": doc.page_content[:220] + ("..." if len(doc.page_content) > 220 else ""),
            }
        )

    # 4. Generate grounded multimodal answer via Gemini
    answer_text = answer_multimodal_question(
        question=question,
        text_contexts=text_contexts,
        html_tables=html_tables,
        image_paths=image_paths,
        chat_history=history,
    )

    # 5. Save assistant reply + sources in MySQL
    assistant_msg = ChatMessage(
        paper_id=paper_id,
        role="assistant",
        content=answer_text,
        sources_json=sources,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return assistant_msg
