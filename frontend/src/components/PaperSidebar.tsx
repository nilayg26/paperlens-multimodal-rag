"use client";

import React, { useRef, useState } from "react";
import {
  FileText,
  UploadCloud,
  Trash2,
  Loader2,
  CheckCircle2,
  AlertCircle,
  BookOpen,
} from "lucide-react";
import { PaperSummary } from "@/lib/api";

interface PaperSidebarProps {
  papers: PaperSummary[];
  selectedPaperId: number | null;
  onSelectPaper: (id: number) => void;
  onUploadFile: (file: File) => Promise<void>;
  onDeletePaper: (id: number) => Promise<void>;
  isUploading: boolean;
}

export default function PaperSidebar({
  papers,
  selectedPaperId,
  onSelectPaper,
  onUploadFile,
  onDeletePaper,
  isUploading,
}: PaperSidebarProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      await onUploadFile(file);
      e.target.value = "";
    }
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.type === "application/pdf") {
      await onUploadFile(file);
    }
  };

  return (
    <aside className="w-72 shrink-0 border-r border-slate-200 bg-slate-50/70 flex flex-col h-full">
      {/* App Brand Header */}
      <div className="px-4 py-4 border-b border-slate-200 bg-white flex items-center gap-2.5">
        <div className="h-8 w-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center shadow-sm">
          <BookOpen className="w-4 h-4" />
        </div>
        <div>
          <h1 className="text-sm font-semibold text-slate-900 leading-tight">
            PaperLens AI
          </h1>
          <p className="text-[11px] text-slate-500">Multimodal Research RAG</p>
        </div>
      </div>

      {/* Drag & Drop PDF Upload Zone */}
      <div className="p-3 border-b border-slate-200">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => !isUploading && fileInputRef.current?.click()}
          className={`cursor-pointer rounded-xl border-2 border-dashed p-4 text-center transition-all ${
            isDragging
              ? "border-indigo-500 bg-indigo-50"
              : "border-slate-300 bg-white hover:border-indigo-400 hover:bg-slate-50"
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept="application/pdf"
            onChange={handleFileChange}
            className="hidden"
          />
          {isUploading ? (
            <div className="flex flex-col items-center gap-1.5 text-indigo-600">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="text-xs font-medium">Uploading PDF...</span>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-1.5">
              <UploadCloud className="w-5 h-5 text-indigo-600" />
              <span className="text-xs font-medium text-slate-700">
                Upload Research Paper
              </span>
              <span className="text-[11px] text-slate-400">
                Drop PDF here or click to browse
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Uploaded Papers List */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        <p className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Your Library ({papers.length})
        </p>

        {papers.length === 0 ? (
          <p className="px-2 py-6 text-xs text-slate-400 text-center">
            No papers uploaded yet.
          </p>
        ) : (
          papers.map((paper) => {
            const isSelected = paper.id === selectedPaperId;
            return (
              <div
                key={paper.id}
                onClick={() => onSelectPaper(paper.id)}
                className={`group rounded-lg p-2.5 cursor-pointer transition-all border ${
                  isSelected
                    ? "bg-white border-indigo-200 shadow-sm"
                    : "bg-transparent border-transparent hover:bg-white hover:border-slate-200"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-start gap-2 min-w-0">
                    <FileText
                      className={`w-4 h-4 mt-0.5 shrink-0 ${
                        isSelected ? "text-indigo-600" : "text-slate-400"
                      }`}
                    />
                    <div className="min-w-0">
                      <p className="text-xs font-medium text-slate-800 truncate">
                        {paper.title}
                      </p>
                      <div className="flex items-center gap-1 mt-1">
                        {paper.status === "processing" && (
                          <>
                            <Loader2 className="w-3 h-3 text-amber-500 animate-spin shrink-0" />
                            <span className="text-[11px] text-amber-600 truncate">
                              {paper.status_message}
                            </span>
                          </>
                        )}
                        {paper.status === "ready" && (
                          <>
                            <CheckCircle2 className="w-3 h-3 text-emerald-500 shrink-0" />
                            <span className="text-[11px] text-emerald-600">
                              Ready
                            </span>
                          </>
                        )}
                        {paper.status === "failed" && (
                          <>
                            <AlertCircle className="w-3 h-3 text-rose-500 shrink-0" />
                            <span className="text-[11px] text-rose-600 truncate">
                              Failed
                            </span>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeletePaper(paper.id);
                    }}
                    title="Delete paper"
                    className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-rose-50 text-slate-400 hover:text-rose-600 transition-opacity"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}
