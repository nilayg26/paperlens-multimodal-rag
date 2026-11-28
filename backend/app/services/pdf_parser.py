"""
PDF Parser Service using Unstructured.
Partitions an academic PDF into atomic elements (text, tables, images)
and groups them cleanly by section titles using `chunk_by_title`.
"""

import base64
import io
from dataclasses import dataclass, field
from pathlib import Path
from PIL import Image
from unstructured.partition.pdf import partition_pdf

# Minimum dimensions and file size to keep an extracted image.
# Filters out tiny decorative journal logos, badges, and bullet icons.
MIN_IMAGE_BYTES = 8 * 1024
MIN_IMAGE_DIMENSION = 100


@dataclass
class ParsedTable:
    """Represents an extracted table with its HTML representation."""
    html: str
    page_number: int | None = None


@dataclass
class ParsedImage:
    """Represents an extracted figure/chart saved as a local PNG."""
    image_path: str
    image_url: str
    page_number: int | None = None


@dataclass
class ParsedChunk:
    """
    A section-grouped chunk from the PDF.
    May contain plain text, plus any tables and images that appeared in that section.
    """
    text: str
    page_number: int | None = None
    tables: list[ParsedTable] = field(default_factory=list)
    images: list[ParsedImage] = field(default_factory=list)


def parse_research_pdf(pdf_path: str, paper_id: int, assets_dir: Path) -> list[ParsedChunk]:
    """
    Parse a research paper PDF into section-aware multimodal chunks.

    How it works:
    1. `partition_pdf` with `strategy="hi_res"` uses layout detection + OCR
       to accurately read multi-column academic PDFs, extract tables as HTML,
       and crop figures as base64-encoded images.
    2. `chunk_by_title` merges paragraphs under the same section heading so
       context is preserved across chunks.
    3. Extracted base64 images are decoded and saved as PNG files under
       `storage/assets/<paper_id>/` so both the UI and Gemini can load them.
    """
    paper_assets_dir = assets_dir / str(paper_id)
    paper_assets_dir.mkdir(parents=True, exist_ok=True)

    # Run Unstructured's hi-res partitioning + title-based chunking
    elements = partition_pdf(
        filename=pdf_path,
        strategy="hi_res",
        infer_table_structure=True,
        extract_image_block_types=["Image"],
        extract_image_block_to_payload=True,
        chunking_strategy="by_title",
        max_characters=3000,
        combine_text_under_n_chars=500,
        new_after_n_chars=2400,
    )

    parsed_chunks: list[ParsedChunk] = []
    image_counter = 0

    for element in elements:
        chunk_text = (element.text or "").strip()
        page_num = getattr(element.metadata, "page_number", None)

        tables: list[ParsedTable] = []
        images: list[ParsedImage] = []

        # `CompositeElement` stores original sub-elements inside `metadata.orig_elements`
        orig_elements = getattr(element.metadata, "orig_elements", None) or [element]

        for sub in orig_elements:
            sub_category = getattr(sub, "category", "")
            sub_page = getattr(sub.metadata, "page_number", page_num)

            # 1. Extract HTML representation for tables
            if sub_category == "Table":
                html = getattr(sub.metadata, "text_as_html", None)
                if html:
                    tables.append(ParsedTable(html=html, page_number=sub_page))

            # 2. Decode and save base64 figures/charts as PNG files (skip tiny decorative icons)
            elif sub_category == "Image":
                b64_data = getattr(sub.metadata, "image_base64", None)
                if b64_data:
                    raw_bytes = base64.b64decode(b64_data)
                    if len(raw_bytes) < MIN_IMAGE_BYTES:
                        continue
                    try:
                        with Image.open(io.BytesIO(raw_bytes)) as pil_img:
                            width, height = pil_img.size
                        if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
                            continue
                    except Exception:
                        continue

                    image_counter += 1
                    filename = f"fig_{image_counter}.png"
                    disk_path = paper_assets_dir / filename
                    disk_path.write_bytes(raw_bytes)

                    images.append(
                        ParsedImage(
                            image_path=str(disk_path),
                            image_url=f"/static/assets/{paper_id}/{filename}",
                            page_number=sub_page,
                        )
                    )

        # Only keep chunks that have meaningful text, tables, or images
        if chunk_text or tables or images:
            parsed_chunks.append(
                ParsedChunk(
                    text=chunk_text,
                    page_number=page_num,
                    tables=tables,
                    images=images,
                )
            )

    return parsed_chunks
