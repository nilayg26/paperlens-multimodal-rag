"""
Ingestion Pipeline Service.
Runs in a FastAPI BackgroundTask after a PDF is uploaded:
1. Parses the PDF into text, HTML tables, and PNG figures (Unstructured).
2. Summarizes tables & figures with Gemini so they are searchable.
3. Saves extracted assets to MySQL (`PaperAsset`) for the dashboard gallery.
4. Indexes text + summaries into ChromaDB with raw tables/image paths in metadata.
5. Generates a structured Paper Brief and marks the paper as `ready`.
"""

from langchain_core.documents import Document

from app.config import settings
from app.database.connection import SessionLocal
from app.database.models import Paper, PaperAsset
from app.services.multimodal_llm import (
    generate_paper_brief,
    summarize_figure_image,
    summarize_table_html,
)
from app.services.pdf_parser import parse_research_pdf
from app.services.vector_store import (
    add_documents_to_vector_store,
    serialize_list_metadata,
)


def _update_status(db, paper: Paper, status: str, message: str) -> None:
    """Helper to persist live ingestion progress in MySQL."""
    paper.status = status
    paper.status_message = message
    db.commit()


def run_ingestion_pipeline(paper_id: int) -> None:
    """
    End-to-end multimodal ingestion for a single uploaded research paper.
    Designed to be modular so it can later be moved into a Celery task if needed.
    """
    db = SessionLocal()
    try:
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            return

        # Step 1: Partition PDF into text, tables, and images
        _update_status(db, paper, "processing", "Parsing PDF layout, tables, and figures...")
        chunks = parse_research_pdf(
            pdf_path=paper.file_path,
            paper_id=paper.id,
            assets_dir=settings.assets_dir,
        )

        # Step 2: Summarize multimodal elements and build LangChain Documents
        _update_status(db, paper, "processing", f"Summarizing {len(chunks)} sections with Gemini...")
        langchain_docs: list[Document] = []
        full_text_for_brief: list[str] = []

        for idx, chunk in enumerate(chunks):
            searchable_parts: list[str] = []
            table_html_list: list[str] = []
            image_path_list: list[str] = []

            if chunk.text:
                searchable_parts.append(chunk.text)
                full_text_for_brief.append(chunk.text)

            # Summarize each table and save to MySQL PaperAsset
            for table in chunk.tables:
                table_summary = summarize_table_html(table.html)
                searchable_parts.append(f"[Table Summary]: {table_summary}")
                table_html_list.append(table.html)

                db.add(
                    PaperAsset(
                        paper_id=paper.id,
                        asset_type="table",
                        page_number=table.page_number,
                        html_content=table.html,
                        summary=table_summary,
                    )
                )

            # Summarize each figure PNG and save to MySQL PaperAsset
            for img in chunk.images:
                img_summary = summarize_figure_image(img.image_path)
                searchable_parts.append(f"[Figure Summary]: {img_summary}")
                image_path_list.append(img.image_path)

                db.add(
                    PaperAsset(
                        paper_id=paper.id,
                        asset_type="image",
                        page_number=img.page_number,
                        image_url=img.image_url,
                        image_path=img.image_path,
                        summary=img_summary,
                    )
                )

            combined_content = "\n\n".join(searchable_parts).strip()
            if not combined_content:
                continue

            # Store searchable summary in `page_content`, raw assets in `metadata`
            langchain_docs.append(
                Document(
                    page_content=combined_content,
                    metadata={
                        "paper_id": paper.id,
                        "chunk_index": idx,
                        "page_number": chunk.page_number or 0,
                        "tables_html": serialize_list_metadata(table_html_list),
                        "image_paths": serialize_list_metadata(image_path_list),
                    },
                )
            )

        db.commit()

        # Step 3: Embed and store in ChromaDB
        _update_status(db, paper, "processing", "Indexing embeddings in ChromaDB...")
        add_documents_to_vector_store(langchain_docs)

        # Step 4: Generate structured 1-page Paper Brief
        _update_status(db, paper, "processing", "Generating structured paper brief...")
        brief = generate_paper_brief(
            paper_title=paper.title,
            sample_text="\n\n".join(full_text_for_brief),
        )
        paper.brief_json = brief

        # Done!
        _update_status(db, paper, "ready", "Ready for analysis")

    except Exception as exc:
        # Mark paper as failed with a clear message for the UI
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if paper:
            _update_status(db, paper, "failed", f"Ingestion failed: {str(exc)[:200]}")
    finally:
        db.close()
