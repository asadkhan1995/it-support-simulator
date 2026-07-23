"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { PriorityBadge } from "@/components/ticket/PriorityBadge";
import { scenarioApi, ticketApi, TicketOut, userApi, UserOut } from "@/lib/api";

const DIFFICULTIES = ["easy", "medium", "hard", "expert", "interview"];
const GAME_MODES = ["career", "sandbox", "interview", "company"];

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserOut | null>(null);
  const [tickets, setTickets] = useState<TicketOut[]>([]);
  const [difficulty, setDifficulty] = useState("medium");
  const [gameMode, setGameMode] = useState("career");
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      router.push("/login");
      return;
    }
    Promise.all([userApi.me(), ticketApi.list()])
      .then(([userRes, ticketsRes]) => {
        setUser(userRes.data);
        setTickets(ticketsRes.data);
      })
      .catch(() => router.push("/login"))
      .finally(() => setLoading(false));
  }, [router]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await scenarioApi.generate({ difficulty, game_mode: gameMode });
      router.push(`/tickets/${res.data.id}`);
    } catch {
      alert("Couldn't generate a scenario right now. Check that AI provider keys are configured.");
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <CenteredMessage text="Loading queue..." />;

  const xpIntoLevel = user ? user.xp % 500 : 0;
  const xpPercent = (xpIntoLevel / 500) * 100;

  return (
    <main className="mx-auto max-w-5xl px-6 py-10">
      <header className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="font-terminal text-xl text-signal-green">dashboard</h1>
          <p className="text-sm text-console-muted">Welcome back, {user?.username}.</p>
        </div>
        <Link href="/leaderboard" className="text-sm text-console-muted hover:text-signal-green">
          Leaderboard &rarr;
        </Link>
      </header>

      {user && (
        <section className="mb-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <Stat label="Level" value={String(user.level)} />
          <Stat label="Coins" value={String(user.coins)} />
          <Stat label="Streak" value={`${user.current_streak}d`} />
          <Stat label="XP to next level" value={`${xpIntoLevel}/500`} />
        </section>
      )}

      {user && (
        <div className="mb-10 h-2 w-full overflow-hidden rounded-full bg-console-panelAlt">
          <div className="h-full rounded-full bg-signal-green transition-all" style={{ width: `${xpPercent}%` }} />
        </div>
      )}

      <section className="mb-10 rounded-lg border border-console-border bg-console-panel p-6 shadow-panel">
        <h2 className="mb-4 font-terminal text-sm text-console-muted">Pull a new ticket</h2>
        <div className="flex flex-wrap items-end gap-4">
          <div>
            <label className="mb-1 block text-xs text-console-muted">Difficulty</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none"
            >
              {DIFFICULTIES.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-console-muted">Mode</label>
            <select
              value={gameMode}
              onChange={(e) => setGameMode(e.target.value)}
              className="rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none"
            >
              {GAME_MODES.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="rounded-md bg-signal-green px-6 py-2.5 font-medium text-console-bg transition hover:opacity-90 disabled:opacity-50"
          >
            {generating ? "Generating..." : "Generate ticket"}
          </button>
        </div>
      </section>

      <section>
        <h2 className="mb-4 font-terminal text-sm text-console-muted">Your tickets</h2>
        <div className="overflow-hidden rounded-lg border border-console-border">
          <table className="w-full text-left text-sm">
            <thead className="bg-console-panelAlt text-xs uppercase tracking-wide text-console-muted">
              <tr>
                <th className="px-4 py-3">Ticket</th>
                <th className="px-4 py-3">Priority</th>
                <th className="px-4 py-3">Subject</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {tickets.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-console-muted">
                    No tickets yet — generate your first one above.
                  </td>
                </tr>
              )}
              {tickets.map((t) => (
                <tr
                  key={t.id}
                  onClick={() => router.push(`/tickets/${t.id}`)}
                  className="cursor-pointer border-t border-console-border bg-console-panel hover:bg-console-panelAlt"
                >
                  <td className="px-4 py-3 font-terminal">{t.ticket_number}</td>
                  <td className="px-4 py-3">
                    <PriorityBadge priority={t.priority} />
                  </td>
                  <td className="px-4 py-3">{t.subject}</td>
                  <td className="px-4 py-3 capitalize text-console-muted">{t.status.replace(/_/g, " ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-console-border bg-console-panel p-4">
      <p className="text-xs text-console-muted">{label}</p>
      <p className="font-terminal text-lg text-console-text">{value}</p>
    </div>
  );
}

function CenteredMessage({ text }: { text: string }) {
  return (
    <main className="flex min-h-screen items-center justify-center">
      <p className="font-terminal text-sm text-console-muted">{text}</p>
    </main>
  );
}
