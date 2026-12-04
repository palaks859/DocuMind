import React, { useState } from "react";
import { FolderPlus, Layers, Plus, X } from "lucide-react";
import { api } from "../api";
import type { Workspace } from "../types";

interface WorkspaceSwitcherProps {
  workspaces: Workspace[];
  activeWs: Workspace | null;
  onSelect: (ws: Workspace) => void;
  onCreated: (ws: Workspace) => void;
  onError: (msg: string) => void;
}

export function WorkspaceSwitcher({
  workspaces,
  activeWs,
  onSelect,
  onCreated,
  onError,
}: WorkspaceSwitcherProps) {
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    try {
      const created = await api.createWorkspace(
        name.trim(),
        description.trim() || "Enterprise document workspace"
      );
      onCreated(created);
      setName("");
      setDescription("");
      setCreating(false);
    } catch (err) {
      onError(err instanceof Error ? err.message : "Failed to create workspace");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="relative flex items-center gap-2">
      <div className="relative flex items-center">
        <Layers className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400 absolute left-2.5 pointer-events-none" />
        <select
          aria-label="Active workspace"
          value={activeWs?.id ?? ""}
          onChange={(e) => {
            const found = workspaces.find((w) => w.id === e.target.value);
            if (found) onSelect(found);
          }}
          style={{
            backgroundColor: "var(--bg-subtle)",
            borderColor: "var(--border-subtle)",
            color: "var(--text-primary)",
          }}
          className="rounded-xl border pl-8 pr-3 py-1.5 text-sm font-medium focus:border-indigo-500 focus:outline-none min-w-[200px] transition"
        >
          {workspaces.length === 0 ? (
            <option value="">Setting up workspace...</option>
          ) : (
            workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name} ({ws.role})
              </option>
            ))
          )}
        </select>
      </div>

      <button
        type="button"
        onClick={() => setCreating((prev) => !prev)}
        style={{ backgroundColor: "var(--accent)" }}
        className="inline-flex items-center gap-1.5 rounded-xl hover:opacity-95 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition cursor-pointer"
      >
        <Plus className="w-3.5 h-3.5" />
        New Workspace
      </button>

      {creating && (
        <div
          style={{
            backgroundColor: "var(--bg-elevated)",
            borderColor: "var(--border-strong)",
            color: "var(--text-primary)",
          }}
          className="absolute left-0 top-11 z-50 w-80 rounded-2xl border p-4 shadow-xl"
        >
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <FolderPlus className="w-4 h-4 text-indigo-600" />
              Create Workspace
            </div>
            <button
              type="button"
              onClick={() => setCreating(false)}
              style={{ color: "var(--text-muted)" }}
              className="hover:opacity-80"
              aria-label="Close modal"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <form onSubmit={handleCreate} className="space-y-3">
            <div>
              <label style={{ color: "var(--text-secondary)" }} className="block text-xs font-medium mb-1">
                Workspace Name
              </label>
              <input
                type="text"
                required
                autoFocus
                placeholder="e.g., Vendor Contracts"
                value={name}
                onChange={(e) => setName(e.target.value)}
                style={{
                  backgroundColor: "var(--bg-subtle)",
                  borderColor: "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
                className="w-full rounded-xl border px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label style={{ color: "var(--text-secondary)" }} className="block text-xs font-medium mb-1">
                Description (optional)
              </label>
              <input
                type="text"
                placeholder="Scope or team notes"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                style={{
                  backgroundColor: "var(--bg-subtle)",
                  borderColor: "var(--border-subtle)",
                  color: "var(--text-primary)",
                }}
                className="w-full rounded-xl border px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setCreating(false)}
                style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}
                className="rounded-xl border px-3 py-1.5 text-xs font-medium hover:opacity-80"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting || !name.trim()}
                style={{ backgroundColor: "var(--accent)" }}
                className="rounded-xl disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white"
              >
                {submitting ? "Creating..." : "Create"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
