"use client";

import { useEffect, useState } from "react";
import { ticketApi } from "@/lib/api";

interface TicketHint {
  id: string;
  hint_number: number;
  hint_text: string;
  points_cost: number;
  created_at: string;
}

const MAX_HINTS = 3;

export function RequiredStepsPanel({ ticketId, disabled }: { ticketId: string; disabled?: boolean }) {
  const [hints, setHints] = useState<TicketHint[]>([]);
  const [loading, setLoading] = useState(true);
  const [requesting, setRequesting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    ticketApi
      .listHints(ticketId)
      .then((res: any) => setHints(res.data))
      .finally(() => setLoading(false));
  }, [ticketId]);

  const hintsRemaining = MAX_HINTS - hints.length;

  const requestHint = async () => {
    setRequesting(true);
    setError(null);
    try {
      const res = await ticketApi.requestHint(ticketId);
      setHints((prev) => [...prev, res.data as any]);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Couldn't get a hint right now.");
    } finally {
      setRequesting(false);
    }
  };

  return (
    <section className="rounded-lg border border-console-border bg-console-panel p-6">
      <h2 className="mb-3 font-terminal text-xs uppercase tracking-wide text-console-muted">
        Need a nudge?
      </h2>

      {loading ? (
        <p className="text-sm text-console-muted">Loading hints...</p>
      ) : (
        <div className="mb-3 space-y-2">
          {hints.map((h) => (
            <div key={h.id} className="rounded-md bg-console-panelAlt px-3 py-2 text-sm">
              <span className="mr-2 font-medium text-signal-amber">Hint {h.hint_number}:</span>
              {h.hint_text}
            </div>
          ))}
          {hints.length === 0 && (
            <p className="text-sm text-console-muted">
              No hints requested yet. Ask the AI for a nudge if you're stuck.
            </p>
          )}
        </div>
      )}

      {error && <p className="mb-2 text-sm text-red-400">{error}</p>}

      <button
        onClick={requestHint}
        disabled={disabled || requesting || hintsRemaining <= 0}
        className="w-full rounded-md border border-console-border px-4 py-2.5 text-sm font-medium hover:border-signal-amber/50 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {requesting
          ? "Thinking..."
          : hintsRemaining <= 0
          ? "No hints remaining"
          : "Request AI Hint"}
      </button>
      <p className="mt-2 text-center text-xs text-console-muted">
        -5 points per hint &middot; {Math.max(0, hintsRemaining)} hint{hintsRemaining === 1 ? "" : "s"} remaining
      </p>
    </section>
  );
}