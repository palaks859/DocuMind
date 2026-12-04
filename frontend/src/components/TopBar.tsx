import React from "react";
import { ChevronRight, HelpCircle, Moon, ShieldCheck, Sun } from "lucide-react";
import type { StoredUser } from "../api";
import type { Workspace } from "../types";
import { ProfileMenu } from "./ProfileMenu";
import { WorkspaceSwitcher } from "./WorkspaceSwitcher";

interface TopBarProps {
  workspaces: Workspace[];
  activeWs: Workspace | null;
  user: StoredUser | null;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onSelectWorkspace: (ws: Workspace) => void;
  onWorkspaceCreated: (ws: Workspace) => void;
  onOpenHelp: () => void;
  onLogout: () => void;
  onError: (msg: string) => void;
}

export function TopBar({
  workspaces,
  activeWs,
  user,
  theme,
  onToggleTheme,
  onSelectWorkspace,
  onWorkspaceCreated,
  onOpenHelp,
  onLogout,
  onError,
}: TopBarProps) {
  return (
    <header
      style={{
        backgroundColor: "var(--bg-surface)",
        borderColor: "var(--border-subtle)",
      }}
      className="h-14 border-b px-4 flex items-center justify-between shrink-0"
    >
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div
            style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
            className="w-8 h-8 rounded-xl flex items-center justify-center"
          >
            <ShieldCheck className="w-4 h-4" />
          </div>
          <span style={{ color: "var(--text-primary)" }} className="font-bold tracking-tight text-base">
            DocuMind
          </span>
        </div>

        <ChevronRight style={{ color: "var(--text-muted)" }} className="w-4 h-4 hidden sm:block" />

        <WorkspaceSwitcher
          workspaces={workspaces}
          activeWs={activeWs}
          onSelect={onSelectWorkspace}
          onCreated={onWorkspaceCreated}
          onError={onError}
        />
      </div>

      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onOpenHelp}
          title="Workflow guide & sample prompts"
          aria-label="Open help guide"
          style={{
            backgroundColor: "var(--bg-subtle)",
            borderColor: "var(--border-subtle)",
            color: "var(--text-secondary)",
          }}
          className="inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-medium hover:opacity-85 transition cursor-pointer"
        >
          <HelpCircle className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
          <span className="hidden md:inline">Help</span>
        </button>

        <button
          type="button"
          onClick={onToggleTheme}
          title={theme === "light" ? "Switch to dark theme" : "Switch to light theme"}
          aria-label="Toggle color theme"
          style={{
            backgroundColor: "var(--bg-subtle)",
            borderColor: "var(--border-subtle)",
            color: "var(--text-secondary)",
          }}
          className="rounded-xl border p-1.5 hover:opacity-85 transition cursor-pointer"
        >
          {theme === "light" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
        </button>

        <ProfileMenu
          user={user}
          activeWs={activeWs}
          theme={theme}
          onToggleTheme={onToggleTheme}
          onLogout={onLogout}
        />
      </div>
    </header>
  );
}
