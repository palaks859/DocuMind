import React, { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  CheckCircle2,
  FileSearch,
  FileText,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
} from "lucide-react";

interface LoginPageProps {
  authMode: "login" | "register";
  setAuthMode: (mode: "login" | "register") => void;
  fullName: string;
  setFullName: (v: string) => void;
  email: string;
  setEmail: (v: string) => void;
  password: string;
  setPassword: (v: string) => void;
  authError: string | null;
  authLoading: boolean;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onSubmit: (e: React.FormEvent) => void;
}

const DEMO_STEPS = [
  {
    badge: "Step 1 · Page-Aware Indexing",
    doc: "Master_Services_Agreement.pdf",
    page: "Page 4 · Section 8.2",
    quote: "Vendor commits to 99.9% monthly uptime availability with automatic service credits.",
    answer: "SLA Uptime Guarantee: 99.9% monthly availability [S1]",
    status: "INDEXED · 14 CHUNKS",
  },
  {
    badge: "Step 2 · Citation-Grounded Q&A",
    doc: "Enterprise_DPA_2026.pdf",
    page: "Page 7 · Clause 11.4",
    quote: "Aggregate liability shall not exceed 12 months of fees paid prior to the claim.",
    answer: "Liability Cap: Capped at 12 months of fees paid [S1]",
    status: "VERIFIED CITATION",
  },
  {
    badge: "Step 3 · Compliance Audit",
    doc: "Vendor_Security_Addendum.docx",
    page: "Page 2 · SOC2 Rule",
    quote: "Provider maintains annual SOC 2 Type II certification and 24-hour breach notice.",
    answer: "SOC 2 Type II & Breach Notice Criterion: PASS [S1]",
    status: "AUDIT PASSED",
  },
];

export function LoginPage({
  authMode,
  setAuthMode,
  fullName,
  setFullName,
  email,
  setEmail,
  password,
  setPassword,
  authError,
  authLoading,
  theme,
  onToggleTheme,
  onSubmit,
}: LoginPageProps) {
  const [demoIdx, setDemoIdx] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setDemoIdx((prev) => (prev + 1) % DEMO_STEPS.length);
    }, 3600);
    return () => window.clearInterval(timer);
  }, []);

  const activeDemo = DEMO_STEPS[demoIdx];

  return (
    <div
      style={{ backgroundColor: "var(--bg-canvas)", color: "var(--text-primary)" }}
      className="min-h-screen grid grid-cols-1 lg:grid-cols-12"
    >
      {/* Left Brand Showcase with Live Animated UI Preview */}
      <div
        style={{ background: "var(--hero-gradient)", borderColor: "var(--border-subtle)" }}
        className="relative hidden lg:flex lg:col-span-6 flex-col justify-between p-10 xl:p-12 border-r overflow-hidden"
      >
        {/* Ambient Soft-Indigo Orbs */}
        <motion.div
          aria-hidden="true"
          animate={{ x: [0, 28, 0], y: [0, -20, 0], scale: [1, 1.07, 1] }}
          transition={{ duration: 14, repeat: Infinity, ease: "easeInOut" }}
          className="pointer-events-none absolute -top-24 -left-24 w-96 h-96 rounded-full bg-indigo-500/15 blur-3xl"
        />
        <motion.div
          aria-hidden="true"
          animate={{ x: [0, -24, 0], y: [0, 24, 0], scale: [1, 1.09, 1] }}
          transition={{ duration: 18, repeat: Infinity, ease: "easeInOut" }}
          className="pointer-events-none absolute -bottom-28 right-0 w-[28rem] h-[28rem] rounded-full bg-violet-500/15 blur-3xl"
        />

        {/* Brand Header */}
        <div className="relative z-10 flex items-center gap-3">
          <motion.div
            whileHover={{ rotate: -6, scale: 1.05 }}
            style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
            className="w-10 h-10 rounded-2xl flex items-center justify-center shadow-md"
          >
            <ShieldCheck className="w-5 h-5" />
          </motion.div>
          <div>
            <span className="text-lg font-bold tracking-tight">DocuMind</span>
            <p style={{ color: "var(--text-secondary)" }} className="text-xs">
              Enterprise Document Intelligence Studio
            </p>
          </div>
        </div>

        {/* Hero Copy + Animated Live Workspace Preview Card */}
        <div className="relative z-10 max-w-lg space-y-6 my-auto">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="space-y-2.5"
          >
            <span
              style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent-text)" }}
              className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Evidence-First Contract & Policy Review
            </span>
            <h1 className="text-3xl font-bold tracking-tight leading-tight">
              Turn complex agreements into verified, auditable answers.
            </h1>
            <p style={{ color: "var(--text-secondary)" }} className="text-sm leading-relaxed">
              Upload contracts, inspect page-linked source chunks side-by-side, and run structured extractions with full reviewer provenance.
            </p>
          </motion.div>

          {/* Live Interactive Animated Studio Preview */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.12 }}
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
            }}
            className="rounded-2xl border p-4 shadow-xl space-y-3.5"
          >
            {/* Window Chrome & Step Dots */}
            <div className="flex items-center justify-between border-b pb-2.5" style={{ borderColor: "var(--border-subtle)" }}>
              <div className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-400/80" />
                <span className="w-2.5 h-2.5 rounded-full bg-amber-400/80" />
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400/80" />
                <span style={{ color: "var(--text-muted)" }} className="ml-2 text-[11px] font-medium">
                  Live Studio Preview
                </span>
              </div>
              <div className="flex items-center gap-1.5">
                {DEMO_STEPS.map((step, i) => (
                  <button
                    key={step.badge}
                    type="button"
                    onClick={() => setDemoIdx(i)}
                    aria-label={`Preview ${step.badge}`}
                    style={{
                      backgroundColor: i === demoIdx ? "var(--accent)" : "var(--border-strong)",
                    }}
                    className={`h-1.5 rounded-full transition-all cursor-pointer ${
                      i === demoIdx ? "w-6" : "w-1.5"
                    }`}
                  />
                ))}
              </div>
            </div>

            {/* Animated Stage Content */}
            <AnimatePresence mode="wait">
              <motion.div
                key={activeDemo.badge}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.28 }}
                className="space-y-3"
              >
                <div className="flex items-center justify-between">
                  <span
                    style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent-text)" }}
                    className="rounded-lg px-2.5 py-1 text-[11px] font-semibold"
                  >
                    {activeDemo.badge}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
                    <CheckCircle2 className="w-3 h-3" />
                    {activeDemo.status}
                  </span>
                </div>

                {/* Simulated Evidence Passage */}
                <div
                  style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
                  className="rounded-xl border p-3 space-y-1.5"
                >
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="inline-flex items-center gap-1.5 font-semibold">
                      <FileText style={{ color: "var(--accent)" }} className="w-3.5 h-3.5" />
                      {activeDemo.doc}
                    </span>
                    <span style={{ color: "var(--text-muted)" }}>{activeDemo.page}</span>
                  </div>
                  <p
                    style={{ borderColor: "var(--accent)" }}
                    className="border-l-2 pl-2.5 text-xs italic leading-relaxed"
                  >
                    "{activeDemo.quote}"
                  </p>
                </div>

                {/* Simulated Grounded Output */}
                <div
                  style={{ backgroundColor: "var(--accent-soft)", borderColor: "var(--accent)" }}
                  className="rounded-xl border px-3 py-2.5 flex items-center gap-2 text-xs font-medium"
                >
                  <FileSearch style={{ color: "var(--accent)" }} className="w-4 h-4 shrink-0" />
                  <span style={{ color: "var(--accent-text)" }}>{activeDemo.answer}</span>
                </div>
              </motion.div>
            </AnimatePresence>
          </motion.div>
        </div>

        <p style={{ color: "var(--text-muted)" }} className="relative z-10 text-xs">
          Workspace-isolated RAG · pgvector Semantic Search · Human-in-the-Loop Audit Logs
        </p>
      </div>

      {/* Right Auth Form Panel */}
      <div className="lg:col-span-6 flex flex-col justify-between p-6 sm:p-10">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 lg:hidden">
            <ShieldCheck style={{ color: "var(--accent)" }} className="w-5 h-5" />
            <span className="font-bold text-base">DocuMind</span>
          </div>
          <div className="ml-auto">
            <button
              type="button"
              onClick={onToggleTheme}
              aria-label="Toggle color theme"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-subtle)",
                color: "var(--text-secondary)",
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium hover:opacity-85 transition cursor-pointer"
            >
              {theme === "light" ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
              {theme === "light" ? "Dark mode" : "Light mode"}
            </button>
          </div>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="w-full max-w-md mx-auto my-auto"
        >
          <div
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-subtle)",
            }}
            className="rounded-2xl border p-8 shadow-lg"
          >
            <div className="mb-6">
              <h2 className="text-xl font-bold tracking-tight">
                {authMode === "login" ? "Welcome back" : "Create your workspace account"}
              </h2>
              <p style={{ color: "var(--text-secondary)" }} className="text-xs mt-1">
                {authMode === "login"
                  ? "Sign in to access your document workspaces and audit runs."
                  : "Register to automatically provision your Default Workspace."}
              </p>
            </div>

            {/* Animated Mode Switcher Pill */}
            <div
              style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
              className="grid grid-cols-2 rounded-xl p-1 mb-6 border"
            >
              {(["login", "register"] as const).map((mode) => {
                const active = authMode === mode;
                return (
                  <button
                    key={mode}
                    type="button"
                    onClick={() => setAuthMode(mode)}
                    className={`relative py-1.5 text-xs font-semibold rounded-lg transition cursor-pointer ${
                      active ? "text-white" : "text-[var(--text-secondary)]"
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="auth-mode-pill"
                        transition={{ type: "spring", stiffness: 380, damping: 30 }}
                        style={{ backgroundColor: "var(--accent)" }}
                        className="absolute inset-0 rounded-lg"
                      />
                    )}
                    <span className="relative z-10">
                      {mode === "login" ? "Sign In" : "Register"}
                    </span>
                  </button>
                );
              })}
            </div>

            {authError && (
              <motion.div
                initial={{ opacity: 0, y: -4 }}
                animate={{ opacity: 1, y: 0 }}
                className="mb-4 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-700 dark:text-rose-300"
              >
                {authError}
              </motion.div>
            )}

            <form onSubmit={onSubmit} className="space-y-4">
              <AnimatePresence initial={false}>
                {authMode === "register" && (
                  <motion.div
                    key="fullname-field"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: "auto" }}
                    exit={{ opacity: 0, height: 0 }}
                    transition={{ duration: 0.2 }}
                    className="overflow-hidden"
                  >
                    <label style={{ color: "var(--text-secondary)" }} className="block text-xs font-medium mb-1">
                      Full Name
                    </label>
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      className="w-full rounded-xl border dm-input px-3.5 py-2 text-sm"
                    />
                  </motion.div>
                )}
              </AnimatePresence>
              <div>
                <label style={{ color: "var(--text-secondary)" }} className="block text-xs font-medium mb-1">
                  Email
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border dm-input px-3.5 py-2 text-sm"
                />
              </div>
              <div>
                <label style={{ color: "var(--text-secondary)" }} className="block text-xs font-medium mb-1">
                  Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border dm-input px-3.5 py-2 text-sm"
                />
              </div>
              <motion.button
                whileHover={{ scale: 1.01 }}
                whileTap={{ scale: 0.99 }}
                type="submit"
                disabled={authLoading}
                style={{ backgroundColor: "var(--accent)" }}
                className="w-full rounded-xl hover:opacity-95 disabled:opacity-50 py-2.5 text-sm font-semibold text-white shadow-sm transition cursor-pointer"
              >
                {authLoading ? "Authenticating..." : authMode === "login" ? "Sign In to Workspace" : "Create Account"}
              </motion.button>
            </form>
          </div>
        </motion.div>

        <div className="h-4" />
      </div>
    </div>
  );
}
