"use client";

import React, { useState } from "react";
import {
  FileText,
  Image as ImageIcon,
  Sparkles,
  MessageSquarePlus,
  Loader2,
  Table2,
} from "lucide-react";
import { API_BASE_URL, PaperAsset, PaperDetail } from "@/lib/api";

interface PaperViewerProps {
  paper: PaperDetail | null;
  onAskAboutAsset: (asset: PaperAsset) => void;
}

type ViewerTab = "pdf" | "assets" | "brief";

export default function PaperViewer({
  paper,
  onAskAboutAsset,
}: PaperViewerProps) {
  const [activeTab, setActiveTab] = useState<ViewerTab>("pdf");

  if (!paper) {
    return (
      <section className="flex-1 flex flex-col items-center justify-center bg-slate-50/40 text-slate-400 p-8 text-center">
        <FileText className="w-12 h-12 mb-3 text-slate-300" />
        <p className="text-sm font-medium text-slate-600">
          Select or upload a research paper
        </p>
        <p className="text-xs text-slate-400 mt-1 max-w-xs">
          We will extract figures, tables, and generate a structured brief so
          you can analyze it with Gemini.
        </p>
      </section>
    );
  }

  const pdfFullUrl = `${API_BASE_URL}${paper.pdf_url}`;

  return (
    <section className="flex-1 flex flex-col h-full bg-white min-w-0">
      {/* Top Bar with Paper Title & Tabs */}
      <div className="px-4 py-2.5 border-b border-slate-200 flex items-center justify-between gap-4 bg-white">
        <h2 className="text-sm font-semibold text-slate-800 truncate">
          {paper.title}
        </h2>

        <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-lg shrink-0">
          <button
            onClick={() => setActiveTab("pdf")}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium transition-all ${
              activeTab === "pdf"
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            PDF
          </button>

          <button
            onClick={() => setActiveTab("assets")}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium transition-all ${
              activeTab === "assets"
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <ImageIcon className="w-3.5 h-3.5" />
            Figures & Tables ({paper.assets.length})
          </button>

          <button
            onClick={() => setActiveTab("brief")}
            className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium transition-all ${
              activeTab === "brief"
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            Paper Brief
          </button>
        </div>
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto bg-slate-50/50">
        {activeTab === "pdf" && (
          <iframe
            src={pdfFullUrl}
            title={paper.title}
            className="w-full h-full border-0"
          />
        )}

        {activeTab === "assets" && (
          <div className="p-5 space-y-4">
            {paper.status === "processing" ? (
              <div className="flex items-center gap-2 text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded-lg p-3">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>{paper.status_message}</span>
              </div>
            ) : paper.assets.length === 0 ? (
              <p className="text-xs text-slate-400 text-center py-12">
                No figures or tables were extracted from this paper.
              </p>
            ) : (
              <div className="grid grid-cols-1 gap-4">
                {paper.assets.map((asset) => (
                  <div
                    key={asset.id}
                    className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm space-y-3"
                  >
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                        {asset.asset_type === "image" ? (
                          <ImageIcon className="w-3.5 h-3.5 text-indigo-600" />
                        ) : (
                          <Table2 className="w-3.5 h-3.5 text-emerald-600" />
                        )}
                        {asset.asset_type === "image" ? "Figure" : "Table"}
                        {asset.page_number ? ` · Page ${asset.page_number}` : ""}
                      </span>

                      <button
                        onClick={() => onAskAboutAsset(asset)}
                        disabled={paper.status !== "ready"}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-indigo-50 text-indigo-700 hover:bg-indigo-100 disabled:opacity-50 transition-colors"
                      >
                        <MessageSquarePlus className="w-3.5 h-3.5" />
                        Ask AI about this
                      </button>
                    </div>

                    {asset.asset_type === "image" && asset.image_url && (
                      <div className="rounded-lg border border-slate-100 bg-slate-50 p-2 flex justify-center">
                        <img
                          src={`${API_BASE_URL}${asset.image_url}`}
                          alt={`Extracted figure on page ${asset.page_number ?? ""}`}
                          className="max-h-72 object-contain rounded"
                        />
                      </div>
                    )}

                    {asset.asset_type === "table" && asset.html_content && (
                      <div
                        className="overflow-x-auto text-xs border border-slate-200 rounded-lg p-2 bg-slate-50 [&_table]:w-full [&_td]:border [&_td]:border-slate-200 [&_td]:px-2 [&_td]:py-1 [&_th]:border [&_th]:border-slate-200 [&_th]:bg-slate-100 [&_th]:px-2 [&_th]:py-1"
                        dangerouslySetInnerHTML={{ __html: asset.html_content }}
                      />
                    )}

                    {asset.summary && (
                      <p className="text-xs text-slate-600 leading-relaxed bg-slate-50 rounded-lg p-2.5 border border-slate-100">
                        <span className="font-semibold text-slate-700">
                          AI Summary:{" "}
                        </span>
                        {asset.summary}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "brief" && (
          <div className="p-6 max-w-3xl mx-auto space-y-4">
            {paper.status === "processing" ? (
              <div className="flex items-center gap-2 text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded-lg p-3">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>{paper.status_message}</span>
              </div>
            ) : !paper.brief_json ? (
              <p className="text-xs text-slate-400 text-center py-12">
                No paper brief available yet.
              </p>
            ) : (
              <>
                {[
                  { label: "TL;DR", value: paper.brief_json.tldr },
                  { label: "Research Problem", value: paper.brief_json.problem },
                  { label: "Methodology", value: paper.brief_json.method },
                  { label: "Key Results", value: paper.brief_json.key_results },
                  { label: "Limitations", value: paper.brief_json.limitations },
                ].map(
                  (section) =>
                    section.value && (
                      <div
                        key={section.label}
                        className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm"
                      >
                        <h3 className="text-xs font-semibold uppercase tracking-wider text-indigo-600 mb-1.5">
                          {section.label}
                        </h3>
                        <p className="text-sm text-slate-700 leading-relaxed">
                          {section.value}
                        </p>
                      </div>
                    )
                )}
              </>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
