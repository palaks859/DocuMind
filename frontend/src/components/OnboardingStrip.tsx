import React, { useState } from "react";
import { CheckCircle2, ClipboardCheck, FileSearch, MessageSquare, Sparkles, Upload, X } from "lucide-react";

interface OnboardingStripProps {
  hasDocuments: boolean;
  hasSelectedDoc: boolean;
  hasMessages: boolean;
  hasExtractedOrChecked: boolean;
}

const DISMISS_KEY = "documind_onboarding_dismissed";

export function OnboardingStrip({
  hasDocuments,
  hasSelectedDoc,
  hasMessages,
  hasExtractedOrChecked,
}: OnboardingStripProps) {
  const [dismissed, setDismissed] = useState<boolean>(() => localStorage.getItem(DISMISS_KEY) === "true");

  if (dismissed) return null;

  const steps = [
    { num: 1, title: "Upload", detail: "Add PDF, DOCX, or TXT", done: hasDocuments, icon: Upload },
    { num: 2, title: "Inspect", detail: "Review indexed passages", done: hasSelectedDoc, icon: FileSearch },
    { num: 3, title: "Ask", detail: "Citation-grounded Q&A", done: hasMessages, icon: MessageSquare },
    { num: 4, title: "Extract & Check", detail: "Fields & compliance audit", done: hasExtractedOrChecked, icon: ClipboardCheck },
  ];

  function handleDismiss() {
    localStorage.setItem(DISMISS_KEY, "true");
    setDismissed(true);
  }

  return (
    <div
      style={{
        background: "var(--hero-gradient)",
        borderColor: "var(--border-subtle)",
        color: "var(--text-primary)",
      }}
      className="border-b px-4 py-2.5 shrink-0"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 overflow-x-auto py-0.5">
          <span
            style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent-text)" }}
            className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold shrink-0"
          >
            <Sparkles className="w-3 h-3" />
            Quickstart
          </span>

          <div className="flex items-center gap-2">
            {steps.map((step) => {
              const Icon = step.icon;
              return (
                <div
                  key={step.num}
                  style={{
                    backgroundColor: "var(--bg-surface)",
                    borderColor: step.done ? "var(--accent)" : "var(--border-subtle)",
                  }}
                  className="flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs shrink-0 transition"
                >
                  {step.done ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  ) : (
                    <Icon style={{ color: "var(--accent)" }} className="w-3.5 h-3.5 shrink-0" />
                  )}
                  <span className="font-semibold">{step.num}. {step.title}</span>
                  <span style={{ color: "var(--text-muted)" }} className="hidden lg:inline">
                    — {step.detail}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <button
          type="button"
          onClick={handleDismiss}
          aria-label="Dismiss quickstart guide"
          style={{ color: "var(--text-muted)" }}
          className="rounded-lg p-1 hover:opacity-80 transition cursor-pointer shrink-0"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
