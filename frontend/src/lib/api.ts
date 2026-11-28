/**
 * Typed API client for communicating with the FastAPI Multimodal RAG backend.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface PaperAsset {
  id: number;
  asset_type: "image" | "table";
  page_number: number | null;
  image_url: string | null;
  image_path: string | null;
  html_content: string | null;
  summary: string | null;
}

export interface PaperBrief {
  tldr?: string;
  problem?: string;
  method?: string;
  key_results?: string;
  limitations?: string;
}

export interface PaperSummary {
  id: number;
  title: string;
  filename: string;
  status: "processing" | "ready" | "failed";
  status_message: string;
  created_at: string;
}

export interface PaperDetail extends PaperSummary {
  pdf_url: string;
  brief_json: PaperBrief | null;
  assets: PaperAsset[];
}

export interface ChatSource {
  page_number: number;
  snippet: string;
}

export interface ChatMessage {
  id: number;
  paper_id: number;
  role: "user" | "assistant";
  content: string;
  sources_json: ChatSource[] | null;
  created_at: string;
}

export async function fetchPapers(): Promise<PaperSummary[]> {
  const res = await fetch(`${API_BASE_URL}/api/papers`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch papers");
  return res.json();
}

export async function fetchPaperDetail(paperId: number): Promise<PaperDetail> {
  const res = await fetch(`${API_BASE_URL}/api/papers/${paperId}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error("Failed to fetch paper details");
  return res.json();
}

export async function uploadPaper(file: File): Promise<PaperSummary> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE_URL}/api/papers/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Upload failed");
  }
  return res.json();
}

export async function deletePaper(paperId: number): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/api/papers/${paperId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error("Failed to delete paper");
}

export async function fetchChatHistory(paperId: number): Promise<ChatMessage[]> {
  const res = await fetch(`${API_BASE_URL}/api/chat/${paperId}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error("Failed to fetch chat history");
  return res.json();
}

export async function askQuestion(
  paperId: number,
  question: string,
  assetId?: number
): Promise<ChatMessage> {
  const res = await fetch(`${API_BASE_URL}/api/chat/${paperId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, asset_id: assetId ?? null }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to get answer");
  }
  return res.json();
}
