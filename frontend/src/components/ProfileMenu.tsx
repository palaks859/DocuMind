import React, { useEffect, useRef, useState } from "react";
import { ChevronDown, LogOut, Moon, Shield, Sun, User } from "lucide-react";
import type { StoredUser } from "../api";
import type { Workspace } from "../types";

interface ProfileMenuProps {
  user: StoredUser | null;
  activeWs: Workspace | null;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onLogout: () => void;
}

export function ProfileMenu({
  user,
  activeWs,
  theme,
  onToggleTheme,
  onLogout,
}: ProfileMenuProps) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const displayName = user?.fullName || "Workspace Member";
  const email = user?.email || "member@documind.local";
  const initials = displayName
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? "")
    .join("") || "U";

  return (
    <div ref={menuRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label="Account profile menu"
        style={{
          backgroundColor: "var(--bg-subtle)",
          borderColor: "var(--border-subtle)",
          color: "var(--text-primary)",
        }}
        className="flex items-center gap-2 rounded-full border pl-1.5 pr-2.5 py-1 text-xs font-medium hover:opacity-90 transition cursor-pointer"
      >
        <span
          style={{ backgroundColor: "var(--accent)" }}
          className="w-7 h-7 rounded-full flex items-center justify-center text-[11px] font-bold text-white"
        >
          {initials}
        </span>
        <span className="hidden sm:inline max-w-[120px] truncate">{displayName}</span>
        <ChevronDown className="w-3.5 h-3.5 opacity-70" />
      </button>

      {open && (
        <div
          style={{
            backgroundColor: "var(--bg-elevated)",
            borderColor: "var(--border-strong)",
            color: "var(--text-primary)",
          }}
          className="absolute right-0 top-11 z-50 w-72 rounded-2xl border p-4 shadow-xl"
        >
          <div className="flex items-start gap-3 pb-3 border-b" style={{ borderColor: "var(--border-subtle)" }}>
            <div
              style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent-text)" }}
              className="w-10 h-10 rounded-full flex items-center justify-center font-bold text-sm shrink-0"
            >
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold truncate">{displayName}</p>
              <p style={{ color: "var(--text-muted)" }} className="text-xs truncate">
                {email}
              </p>
              {activeWs && (
                <span
                  style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent-text)" }}
                  className="mt-1.5 inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold"
                >
                  <Shield className="w-3 h-3" />
                  {activeWs.role} - {activeWs.name}
                </span>
              )}
            </div>
          </div>

          <div className="py-2 space-y-1">
            <div
              style={{ color: "var(--text-secondary)" }}
              className="flex items-center justify-between px-2 py-1.5 text-xs"
            >
              <span className="flex items-center gap-2">
                <User className="w-3.5 h-3.5" />
                Appearance
              </span>
              <button
                type="button"
                onClick={onToggleTheme}
                style={{
                  backgroundColor: "var(--bg-subtle)",
                  borderColor: "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
                className="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium cursor-pointer"
              >
                {theme === "light" ? <Moon className="w-3 h-3" /> : <Sun className="w-3 h-3" />}
                {theme === "light" ? "Dark" : "Light"}
              </button>
            </div>
          </div>

          <div className="pt-2 border-t" style={{ borderColor: "var(--border-subtle)" }}>
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                onLogout();
              }}
              className="w-full flex items-center justify-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 transition cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign Out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
