"""
Multimodal Gemini LLM Service.
Wraps `langchain-google-genai` for:
1. Summarizing extracted HTML tables and figure PNGs for semantic indexing.
2. Generating a structured 1-page Paper Brief (TL;DR, Problem, Method, Results, Limitations).
3. Answering user questions using retrieved text, raw HTML tables, and actual PNG images.
"""

import base64
import json
from pathlib import Path
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings


def get_gemini_llm(temperature: float = 0.2) -> ChatGoogleGenerativeAI:
    """Create a configured Gemini chat/vision model instance."""
    return ChatGoogleGenerativeAI(
        model=settings.gemini_chat_model,
        google_api_key=settings.gemini_api_key,
        temperature=temperature,
    )


def _extract_text(content: object) -> str:
    """
    Normalize LangChain message content to a clean string.
    Some models (e.g., Gemma) return a list like [thinking_text, final_answer];
    in that case we take the final element.
    """
    if isinstance(content, list) and content:
        last_item = content[-1]
        if isinstance(last_item, dict):
            return str(last_item.get("text", "")).strip()
        return str(last_item).strip()
    return str(content).strip()


def _encode_image_base64(image_path: str) -> str:
    """Read a local PNG image and encode it as a base64 data URL string."""
    raw_bytes = Path(image_path).read_bytes()
    return base64.b64encode(raw_bytes).decode("utf-8")


def summarize_table_html(html_table: str) -> str:
    """
    Generate a clear, searchable natural-language summary of an HTML table
    from a research paper (metrics, models compared, key findings).
    """
    llm = get_gemini_llm(temperature=0.1)
    prompt = (
        "You are an expert research assistant. Summarize the following HTML table from an "
        "academic paper in 2-4 concise sentences. Highlight what is being compared, the key "
        "metrics, and the standout numbers or takeaways.\n\n"
        f"HTML Table:\n{html_table}"
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    return _extract_text(response.content)


def summarize_figure_image(image_path: str) -> str:
    """
    Use Gemini Vision to describe an extracted figure/chart/diagram from a paper.
    This description is stored in ChromaDB so users can search for visual content.
    """
    llm = get_gemini_llm(temperature=0.1)
    b64_image = _encode_image_base64(image_path)

    message = HumanMessage(
        content=[
            {
                "type": "text",
                "text": (
                    "You are an expert research assistant. Describe this figure, chart, or "
                    "architecture diagram from a research paper in detail (axes, labels, "
                    "trends, components, and main takeaway) so it can be searched accurately."
                ),
            },
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64_image}"},
            },
        ]
    )
    response = llm.invoke([message])
    return _extract_text(response.content)


def generate_paper_brief(paper_title: str, sample_text: str) -> dict:
    """
    Generate a structured Paper Brief JSON from the paper's key sections.
    Returns: { tldr, problem, method, key_results, limitations }
    """
    llm = get_gemini_llm(temperature=0.2)
    prompt = f"""
You are an expert research paper analyst. Based on the excerpts below from "{paper_title}",
return a JSON object with exactly these 5 keys (keep each value concise, 2-3 sentences max):
- "tldr": One-paragraph executive summary of the paper.
- "problem": What research problem or gap the paper addresses.
- "method": The proposed architecture, algorithm, or approach.
- "key_results": Main experimental findings, datasets, and benchmarks.
- "limitations": Any stated limitations, assumptions, or future work.

Return ONLY valid JSON with no markdown code fences.

Paper Excerpts:
{sample_text[:18000]}
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    raw = _extract_text(response.content)

    # Strip accidental markdown fences if the model includes them
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "tldr": raw,
            "problem": "Could not parse structured fields.",
            "method": "",
            "key_results": "",
            "limitations": "",
        }


def answer_multimodal_question(
    question: str,
    text_contexts: list[str],
    html_tables: list[str],
    image_paths: list[str],
    chat_history: list[dict] | None = None,
) -> str:
    """
    Answer a user's question using retrieved text chunks, raw HTML tables,
    and actual PNG images passed directly to Gemini Vision.
    """
    llm = get_gemini_llm(temperature=0.2)

    system_prompt = (
        "You are a precise Research Paper Analysis Assistant. Answer the user's question "
        "using ONLY the provided paper excerpts, tables, and figure images. "
        "Cite page numbers when available (e.g. [Page 4]). "
        "If the provided context does not contain the answer, clearly say so."
    )

    # Build the multimodal content blocks for HumanMessage
    content_blocks: list[dict] = []

    context_text = "### Retrieved Paper Excerpts:\n"
    for idx, chunk in enumerate(text_contexts, start=1):
        context_text += f"\n--- Excerpt {idx} ---\n{chunk}\n"

    if html_tables:
        context_text += "\n### Retrieved Tables (HTML):\n"
        for idx, table in enumerate(html_tables, start=1):
            context_text += f"\n--- Table {idx} ---\n{table}\n"

    if chat_history:
        recent = chat_history[-4:]  # Keep last 4 turns for conversational continuity
        history_str = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent)
        context_text += f"\n### Recent Conversation:\n{history_str}\n"

    context_text += f"\n### User Question:\n{question}"
    content_blocks.append({"type": "text", "text": context_text})

    # Attach up to 4 relevant figure images so Gemini can inspect charts directly
    for img_path in image_paths[:4]:
        if Path(img_path).exists():
            b64 = _encode_image_base64(img_path)
            content_blocks.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64}"},
                }
            )

    response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=content_blocks)])
    return _extract_text(response.content)
