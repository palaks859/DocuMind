import React from "react";
import { ArrowUpRight, BookOpen, HelpCircle, MessageSquarePlus, ShieldCheck, Sparkles, X } from "lucide-react";

interface HelpDrawerProps {
  open: boolean;
  onClose: () => void;
  onSelectPrompt: (prompt: string) => void;
}

const SAMPLE_PROMPTS = [
  "What is the governing law and contract term?",
  "Summarize the liability cap and indemnification obligations.",
  "What is the monthly uptime SLA guarantee and service credit policy?",
  "What notice period is required for termination?",
];

const FAQS = [
  {
    q: "How does citation-grounded Q&A prevent hallucinations?",
    a: "DocuMind retrieves top matching chunks via pgvector cosine similarity and cites exact passage tags like [S1]. If evidence is missing, it refuses rather than guessing.",
  },
  {
    q: "How do I inspect the exact source of a citation?",
    a: "Click any [S1] badge in an answer to highlight and scroll directly to that page-numbered passage in the center Source Evidence Viewer.",
  },
  {
    q: "What file formats are supported?",
    a: "PDF, DOCX, TXT, and Markdown files are parsed, chunked with page metadata, and indexed automatically on upload.",
  },
  {
    q: "How do Field Extraction and Compliance Checks work?",
    a: "Select an indexed document, switch to Field Extraction or Compliance in the right pane, and approve, reject, or override extracted values with full audit trails.",
  },
];

export function HelpDrawer({ open, onClose, onSelectPrompt }: HelpDrawerProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/35 backdrop-blur-[1px]">
      <div
        style={{
          backgroundColor: "var(--bg-surface)",
          borderColor: "var(--border-subtle)",
          color: "var(--text-primary)",
        }}
        className="w-full max-w-md h-full border-l shadow-2xl flex flex-col overflow-hidden"
      >
        <div
          style={{ background: "var(--hero-gradient)", borderColor: "var(--border-subtle)" }}
          className="px-5 py-4 border-b flex items-center justify-between"
        >
          <div className="flex items-center gap-2.5">
            <div
              style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
              className="w-8 h-8 rounded-xl flex items-center justify-center"
            >
              <HelpCircle className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold">DocuMind Guide & Prompt Helper</h2>
              <p style={{ color: "var(--text-secondary)" }} className="text-xs">
                Quick prompts and answers about workspace features
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close help drawer"
            style={{ color: "var(--text-muted)" }}
            className="rounded-lg p-1.5 hover:opacity-80 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-6">
          <section>
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider mb-2.5" style={{ color: "var(--accent-text)" }}>
              <Sparkles className="w-3.5 h-3.5" />
              Sample Question Chips
            </div>
            <p style={{ color: "var(--text-secondary)" }} className="text-xs mb-3">
              Click any prompt below to pre-fill the Grounded Q&A input for your active workspace:
            </p>
            <div className="space-y-2">
              {SAMPLE_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => {
                    onSelectPrompt(prompt);
                    onClose();
                  }}
                  style={{
                    backgroundColor: "var(--bg-subtle)",
                    borderColor: "var(--border-subtle)",
                    color: "var(--text-primary)",
                  }}
                  className="w-full text-left rounded-xl border px-3.5 py-2.5 text-xs font-medium flex items-center justify-between gap-2 hover:border-indigo-500 transition cursor-pointer group"
                >
                  <span className="flex items-center gap-2">
                    <MessageSquarePlus style={{ color: "var(--accent)" }} className="w-3.5 h-3.5 shrink-0" />
                    {prompt}
                  </span>
                  <ArrowUpRight style={{ color: "var(--text-muted)" }} className="w-3.5 h-3.5 shrink-0 group-hover:translate-x-0.5 transition-transform" />
                </button>
              ))}
            </div>
          </section>

          <section>
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider mb-3" style={{ color: "var(--text-secondary)" }}>
              <BookOpen className="w-3.5 h-3.5" />
              How DocuMind Works
            </div>
            <div className="space-y-2.5">
              {FAQS.map((item) => (
                <div
                  key={item.q}
                  style={{
                    backgroundColor: "var(--bg-subtle)",
                    borderColor: "var(--border-subtle)",
                  }}
                  className="rounded-xl border p-3.5"
                >
                  <p className="text-xs font-semibold mb-1">{item.q}</p>
                  <p style={{ color: "var(--text-secondary)" }} className="text-xs leading-relaxed">
                    {item.a}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </div>

        <div
          style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
          className="px-5 py-3 border-t text-[11px] flex items-center gap-2"
        >
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
          <span>All answers are strictly grounded in uploaded workspace documents.</span>
        </div>
      </div>
    </div>
  );
}
