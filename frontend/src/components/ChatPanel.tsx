"use client";

import React, { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Send, Loader2, Sparkles, ChevronDown, ChevronUp, X } from "lucide-react";
import { ChatMessage, PaperAsset, PaperDetail } from "@/lib/api";

interface ChatPanelProps {
  paper: PaperDetail | null;
  messages: ChatMessage[];
  isAsking: boolean;
  focusedAsset: PaperAsset | null;
  onClearFocusedAsset: () => void;
  onSendQuestion: (question: string, assetId?: number) => Promise<void>;
}

const QUICK_PROMPTS = [
  "Give me a concise TL;DR summary",
  "Explain the core methodology",
  "What are the main experimental results?",
  "What are the limitations & future work?",
];

export default function ChatPanel({
  paper,
  messages,
  isAsking,
  focusedAsset,
  onClearFocusedAsset,
  onSendQuestion,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const [expandedSourcesId, setExpandedSourcesId] = useState<number | null>(
    null
  );
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isAsking]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !paper || paper.status !== "ready" || isAsking) return;

    const q = input.trim();
    const assetId = focusedAsset?.id;
    setInput("");
    onClearFocusedAsset();
    await onSendQuestion(q, assetId);
  };

  return (
    <aside className="w-[400px] shrink-0 border-l border-slate-200 bg-white flex flex-col h-full">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-200 flex items-center gap-2">
        <Sparkles className="w-4 h-4 text-indigo-600" />
        <h2 className="text-sm font-semibold text-slate-800">AI Analyst</h2>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {!paper ? (
          <p className="text-xs text-slate-400 text-center py-10">
            Select a paper to start asking questions.
          </p>
        ) : paper.status === "processing" ? (
          <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 text-xs text-amber-700 flex items-center gap-2.5">
            <Loader2 className="w-4 h-4 animate-spin shrink-0" />
            <span>{paper.status_message}</span>
          </div>
        ) : messages.length === 0 ? (
          <div className="text-center py-8 space-y-3">
            <p className="text-xs text-slate-500">
              Ask anything about this paper, including its charts and tables.
            </p>
            <div className="flex flex-wrap gap-1.5 justify-center">
              {QUICK_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => onSendQuestion(prompt)}
                  disabled={isAsking}
                  className="text-[11px] px-2.5 py-1.5 rounded-full bg-slate-100 hover:bg-indigo-50 text-slate-700 hover:text-indigo-700 transition-colors"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex flex-col ${
                msg.role === "user" ? "items-end" : "items-start"
              }`}
            >
              <div
                className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                  msg.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-100 text-slate-800"
                }`}
              >
                {msg.role === "assistant" ? (
                  <div className="prose prose-xs max-w-none prose-p:my-1 prose-ul:my-1 prose-li:my-0.5">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                ) : (
                  msg.content
                )}
              </div>

              {/* Expandable Sources Drawer */}
              {msg.role === "assistant" &&
                msg.sources_json &&
                msg.sources_json.length > 0 && (
                  <div className="mt-1.5 max-w-[92%]">
                    <button
                      onClick={() =>
                        setExpandedSourcesId(
                          expandedSourcesId === msg.id ? null : msg.id
                        )
                      }
                      className="inline-flex items-center gap-1 text-[11px] text-slate-500 hover:text-indigo-600"
                    >
                      {expandedSourcesId === msg.id ? (
                        <ChevronUp className="w-3 h-3" />
                      ) : (
                        <ChevronDown className="w-3 h-3" />
                      )}
                      Sources used ({msg.sources_json.length})
                    </button>

                    {expandedSourcesId === msg.id && (
                      <div className="mt-1.5 space-y-1.5">
                        {msg.sources_json.map((src, i) => (
                          <div
                            key={i}
                            className="text-[11px] bg-slate-50 border border-slate-200 rounded-lg p-2 text-slate-600"
                          >
                            <span className="font-semibold text-indigo-600">
                              Page {src.page_number}:{" "}
                            </span>
                            {src.snippet}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
            </div>
          ))
        )}

        {isAsking && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-600" />
            <span>Analyzing paper with Gemini...</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Focused Figure/Table Badge (if user clicked "Ask AI about this") */}
      {focusedAsset && (
        <div className="mx-3 mb-2 px-3 py-1.5 rounded-lg bg-indigo-50 border border-indigo-200 flex items-center justify-between text-xs text-indigo-700">
          <span>
            Focused on{" "}
            <strong>
              {focusedAsset.asset_type === "image" ? "Figure" : "Table"}
              {focusedAsset.page_number
                ? ` (Page ${focusedAsset.page_number})`
                : ""}
            </strong>
          </span>
          <button
            onClick={onClearFocusedAsset}
            className="p-0.5 hover:bg-indigo-100 rounded"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Input Form */}
      <form onSubmit={handleSubmit} className="p-3 border-t border-slate-200">
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              paper?.status === "ready"
                ? "Ask about text, figures, or tables..."
                : "Wait for paper to finish processing..."
            }
            disabled={!paper || paper.status !== "ready" || isAsking}
            className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 disabled:bg-slate-50"
          />
          <button
            type="submit"
            disabled={
              !paper || paper.status !== "ready" || isAsking || !input.trim()
            }
            className="p-2 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </form>
    </aside>
  );
}
