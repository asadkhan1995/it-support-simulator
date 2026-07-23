"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { PriorityBadge } from "@/components/ticket/PriorityBadge";
import { ChatPanel } from "@/components/ticket/ChatPanel";
import { TerminalPanel } from "@/components/ticket/TerminalPanel";
import { RequiredStepsPanel } from "@/components/ticket/RequiredStepsPanel";
import { ticketApi, TicketEvaluationOut, TicketOut } from "@/lib/api";

export default function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [ticket, setTicket] = useState<TicketOut | null>(null);
  const [notes, setNotes] = useState<{ id: string; author: string; content: string; created_at: string }[]>([]);
  const [noteInput, setNoteInput] = useState("");
  const [resolution, setResolution] = useState("");
  const [evaluation, setEvaluation] = useState<TicketEvaluationOut | null>(null);
  const [resolving, setResolving] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    const token = localStorage.getItem("access_token");
    if (!token) {
      router.push("/login");
      return;
    }
    Promise.all([ticketApi.get(id), ticketApi.listNotes(id)])
      .then(([ticketRes, notesRes]) => {
        setTicket(ticketRes.data);
        setNotes(notesRes.data as any);
      })
      .finally(() => setLoading(false));
  }, [id, router]);

  const addNote = async () => {
    if (!noteInput.trim() || !id) return;
    const res = await ticketApi.addNote(id, noteInput.trim());
    setNotes((prev) => [...prev, res.data as any]);
    setNoteInput("");
  };

  const handleResolve = async () => {
    if (!resolution.trim() || !id) return;
    setResolving(true);
    try {
      const res = await ticketApi.resolve(id, resolution.trim());
      setEvaluation(res.data);
      const refreshed = await ticketApi.get(id);
      setTicket(refreshed.data);
    } catch (err: any) {
      alert(err?.response?.data?.detail || "Couldn't resolve this ticket.");
    } finally {
      setResolving(false);
    }
  };

  if (loading || !ticket) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <p className="font-terminal text-sm text-console-muted">Loading ticket...</p>
      </main>
    );
  }

  const isResolved = ticket.status === "resolved" || ticket.status === "closed";

  return (
    <main className="mx-auto max-w-6xl px-6 py-10">
      <button onClick={() => router.push("/dashboard")} className="mb-4 text-sm text-console-muted hover:text-signal-green">
        &larr; Back to queue
      </button>

      <header className="mb-6 flex flex-wrap items-start justify-between gap-4 rounded-lg border border-console-border bg-console-panel p-6 shadow-panel">
        <div>
          <div className="mb-2 flex items-center gap-3">
            <span className="font-terminal text-sm text-console-muted">{ticket.ticket_number}</span>
            <PriorityBadge priority={ticket.priority} />
            <span className="rounded border border-console-border px-2 py-0.5 text-xs capitalize text-console-muted">
              {ticket.status.replace(/_/g, " ")}
            </span>
          </div>
          <h1 className="text-xl font-semibold">{ticket.subject}</h1>
          <p className="mt-1 text-sm text-console-muted">
            {ticket.company_name} · {ticket.department} · {ticket.requester_name} · {ticket.operating_system} ·{" "}
            {ticket.asset_tag}
          </p>
        </div>
      </header>

      <section className="mb-6 rounded-lg border border-console-border bg-console-panel p-6">
        <h2 className="mb-2 font-terminal text-xs uppercase tracking-wide text-console-muted">Issue description</h2>
        <p className="text-sm leading-relaxed">{ticket.issue_description}</p>
      </section>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        {ticket.ai_employee && <ChatPanel ticketId={ticket.id} employeeName={ticket.ai_employee.name} />}
        <TerminalPanel ticketId={ticket.id} />
      </div>

      <div className="mb-6">
        <RequiredStepsPanel ticketId={ticket.id} disabled={isResolved} />
      </div>

      <section className="mb-6 rounded-lg border border-console-border bg-console-panel p-6">
        <h2 className="mb-3 font-terminal text-xs uppercase tracking-wide text-console-muted">Ticket notes</h2>
        <div className="mb-3 space-y-2">
          {notes.map((n) => (
            <div key={n.id} className="rounded-md bg-console-panelAlt px-3 py-2 text-sm">
              <span className="mr-2 font-medium text-signal-green">{n.author}:</span>
              {n.content}
            </div>
          ))}
          {notes.length === 0 && <p className="text-sm text-console-muted">No notes yet.</p>}
        </div>
        <div className="flex gap-2">
          <input
            value={noteInput}
            onChange={(e) => setNoteInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && addNote()}
            placeholder="Log a note for this ticket..."
            className="flex-1 rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none focus:border-signal-green"
          />
          <button
            onClick={addNote}
            className="rounded-md border border-console-border px-4 py-2 text-sm hover:border-signal-green/50"
          >
            Add note
          </button>
        </div>
      </section>

      {!isResolved ? (
        <section className="rounded-lg border border-console-border bg-console-panel p-6">
          <h2 className="mb-3 font-terminal text-xs uppercase tracking-wide text-console-muted">
            Resolve this ticket
          </h2>
          <textarea
            value={resolution}
            onChange={(e) => setResolution(e.target.value)}
            rows={4}
            placeholder="Describe the root cause you found and the steps you took to resolve it..."
            className="mb-3 w-full rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none focus:border-signal-green"
          />
          <button
            onClick={handleResolve}
            disabled={resolving}
            className="rounded-md bg-signal-green px-6 py-2.5 font-medium text-console-bg transition hover:opacity-90 disabled:opacity-50"
          >
            {resolving ? "Grading your work..." : "Submit resolution"}
          </button>
        </section>
      ) : (
        evaluation && <EvaluationCard evaluation={evaluation} />
      )}
    </main>
  );
}

function EvaluationCard({ evaluation }: { evaluation: TicketEvaluationOut }) {
  return (
    <section className="rounded-lg border border-signal-green/30 bg-console-panel p-6">
      <h2 className="mb-4 font-terminal text-sm text-signal-green">Performance evaluation</h2>
      <div className="mb-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
        <ScoreStat label="Overall" value={evaluation.overall_score} />
        <ScoreStat label="Problem solving" value={evaluation.problem_solving_score} />
        <ScoreStat label="Communication" value={evaluation.communication_score} />
        <ScoreStat label="Technical" value={evaluation.technical_score} />
      </div>
      <p className="mb-4 text-sm leading-relaxed text-console-text">{evaluation.feedback_summary}</p>
      {evaluation.missed_steps.length > 0 && (
        <div className="mb-3">
          <p className="mb-1 text-xs font-medium text-signal-amber">Missed steps</p>
          <ul className="list-inside list-disc text-sm text-console-muted">
            {evaluation.missed_steps.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      )}
      <p className="mt-4 font-terminal text-sm text-signal-green">
        +{evaluation.xp_awarded} XP &middot; +{evaluation.coins_awarded} coins
      </p>
    </section>
  );
}

function ScoreStat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-md bg-console-panelAlt p-3 text-center">
      <p className="font-terminal text-lg text-signal-green">{Math.round(value)}</p>
      <p className="text-xs text-console-muted">{label}</p>
    </div>
  );
}