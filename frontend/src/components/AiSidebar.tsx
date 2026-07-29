"use client";

import { useState, type FormEvent } from "react";
import type { BoardData } from "@/lib/kanban";
import { apiUrl } from "@/lib/api";

type AiSidebarProps = {
  onBoardUpdate: (board: BoardData) => void;
};

export const AiSidebar = ({ onBoardUpdate }: AiSidebarProps) => {
  const [message, setMessage] = useState("");
  const [reply, setReply] = useState("");
  const [error, setError] = useState("");
  const [isSending, setIsSending] = useState(false);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmedMessage = message.trim();
    if (!trimmedMessage) return;

    setIsSending(true);
    setError("");
    try {
      const response = await fetch(apiUrl("/api/chat"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ message: trimmedMessage }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to reach the AI assistant.");
      setReply(result.response);
      onBoardUpdate(result.board);
      setMessage("");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Unable to reach the AI assistant.");
    } finally {
      setIsSending(false);
    }
  };

  return (
    <aside className="rounded-3xl border border-[var(--stroke)] bg-white p-5 shadow-[var(--shadow)] lg:sticky lg:top-6 lg:h-fit">
      <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">AI assistant</p>
      <h2 className="mt-2 font-display text-xl font-semibold text-[var(--navy-dark)]">Plan the next move</h2>
      <p className="mt-2 text-sm leading-6 text-[var(--gray-text)]">Ask to create, edit, move, or summarize cards.</p>
      {reply && <p className="mt-4 rounded-2xl bg-[var(--surface)] p-3 text-sm leading-6 text-[var(--navy-dark)]">{reply}</p>}
      <form onSubmit={submit} className="mt-4 space-y-3">
        <textarea
          aria-label="Message to AI assistant"
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Move the analytics card to Review"
          rows={5}
          className="w-full resize-none rounded-2xl border border-[var(--stroke)] px-3 py-3 text-sm outline-none focus:border-[var(--primary-blue)]"
        />
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button type="submit" disabled={isSending} className="w-full rounded-2xl bg-[var(--secondary-purple)] px-4 py-3 text-sm font-semibold text-white disabled:opacity-60">
          {isSending ? "Thinking…" : "Ask AI"}
        </button>
      </form>
    </aside>
  );
};
