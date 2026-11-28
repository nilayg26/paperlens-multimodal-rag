"use client";

import React, { useCallback, useEffect, useState } from "react";
import PaperSidebar from "@/components/PaperSidebar";
import PaperViewer from "@/components/PaperViewer";
import ChatPanel from "@/components/ChatPanel";
import {
  askQuestion,
  ChatMessage,
  deletePaper,
  fetchChatHistory,
  fetchPaperDetail,
  fetchPapers,
  PaperAsset,
  PaperDetail,
  PaperSummary,
  uploadPaper,
} from "@/lib/api";

export default function ResearchDashboardPage() {
  const [papers, setPapers] = useState<PaperSummary[]>([]);
  const [selectedPaperId, setSelectedPaperId] = useState<number | null>(null);
  const [paperDetail, setPaperDetail] = useState<PaperDetail | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [focusedAsset, setFocusedAsset] = useState<PaperAsset | null>(null);

  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  const loadPapers = useCallback(async () => {
    try {
      const list = await fetchPapers();
      setPapers(list);
      setSelectedPaperId((prev) => prev ?? (list[0]?.id ?? null));
    } catch {
      setErrorBanner("Cannot reach backend API at http://localhost:8000");
    }
  }, []);

  const loadActivePaper = useCallback(async (paperId: number) => {
    try {
      const [detail, history] = await Promise.all([
        fetchPaperDetail(paperId),
        fetchChatHistory(paperId),
      ]);
      setPaperDetail(detail);
      setMessages(history);
      setErrorBanner(null);
    } catch {
      setErrorBanner("Failed to load paper details.");
    }
  }, []);

  useEffect(() => {
    loadPapers();
  }, [loadPapers]);

  useEffect(() => {
    if (selectedPaperId !== null) {
      setFocusedAsset(null);
      loadActivePaper(selectedPaperId);
    } else {
      setPaperDetail(null);
      setMessages([]);
    }
  }, [selectedPaperId, loadActivePaper]);

  // Poll every 3 seconds while any paper is still processing
  useEffect(() => {
    const hasProcessing = papers.some((p) => p.status === "processing");
    if (!hasProcessing) return;

    const timer = setInterval(async () => {
      const list = await fetchPapers();
      setPapers(list);
      if (selectedPaperId !== null) {
        const detail = await fetchPaperDetail(selectedPaperId);
        setPaperDetail(detail);
      }
    }, 3000);

    return () => clearInterval(timer);
  }, [papers, selectedPaperId]);

  const handleUpload = async (file: File) => {
    setIsUploading(true);
    setErrorBanner(null);
    try {
      const created = await uploadPaper(file);
      await loadPapers();
      setSelectedPaperId(created.id);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (paperId: number) => {
    try {
      await deletePaper(paperId);
      const updated = papers.filter((p) => p.id !== paperId);
      setPapers(updated);
      if (selectedPaperId === paperId) {
        setSelectedPaperId(updated[0]?.id ?? null);
      }
    } catch {
      setErrorBanner("Failed to delete paper.");
    }
  };

  const handleSendQuestion = async (question: string, assetId?: number) => {
    if (selectedPaperId === null) return;
    setIsAsking(true);
    setErrorBanner(null);
    try {
      await askQuestion(selectedPaperId, question, assetId);
      const history = await fetchChatHistory(selectedPaperId);
      setMessages(history);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Failed to get response"
      );
    } finally {
      setIsAsking(false);
    }
  };

  const handleAskAboutAsset = (asset: PaperAsset) => {
    setFocusedAsset(asset);
  };

  return (
    <main className="h-screen w-screen overflow-hidden flex flex-col bg-white">
      {errorBanner && (
        <div className="bg-rose-600 text-white text-xs px-4 py-1.5 flex items-center justify-between">
          <span>{errorBanner}</span>
          <button
            onClick={() => setErrorBanner(null)}
            className="underline ml-4"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="flex-1 flex min-h-0">
        <PaperSidebar
          papers={papers}
          selectedPaperId={selectedPaperId}
          onSelectPaper={setSelectedPaperId}
          onUploadFile={handleUpload}
          onDeletePaper={handleDelete}
          isUploading={isUploading}
        />

        <PaperViewer
          paper={paperDetail}
          onAskAboutAsset={handleAskAboutAsset}
        />

        <ChatPanel
          paper={paperDetail}
          messages={messages}
          isAsking={isAsking}
          focusedAsset={focusedAsset}
          onClearFocusedAsset={() => setFocusedAsset(null)}
          onSendQuestion={handleSendQuestion}
        />
      </div>
    </main>
  );
}
