"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const TYPED_LINE = "INC260708-4417  P2  VPN drops every 20 minutes on Finance laptop...";

export default function LandingPage() {
  const [typed, setTyped] = useState("");

  useEffect(() => {
    let i = 0;
    const interval = setInterval(() => {
      i += 1;
      setTyped(TYPED_LINE.slice(0, i));
      if (i >= TYPED_LINE.length) clearInterval(interval);
    }, 35);
    return () => clearInterval(interval);
  }, []);

  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col items-center justify-center px-6 py-24 text-center">
      <p className="mb-4 font-terminal text-xs uppercase tracking-[0.3em] text-signal-green">
        Level 1 &rarr; Level 3 · Unlimited AI Scenarios
      </p>
      <h1 className="text-4xl font-semibold leading-tight sm:text-6xl">
        Train like it&apos;s a real
        <br />
        <span className="text-signal-green">help desk shift.</span>
      </h1>
      <p className="mt-6 max-w-xl text-console-muted">
        Real tickets. Real employees with real moods. A real terminal. Every scenario is generated
        fresh by AI &mdash; you&apos;ll never solve the same ticket twice.
      </p>

      <div className="mt-10 w-full max-w-xl rounded-lg border border-console-border bg-console-panel p-4 text-left shadow-panel">
        <div className="mb-3 flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-signal-red/70" />
          <span className="h-2.5 w-2.5 rounded-full bg-signal-amber/70" />
          <span className="h-2.5 w-2.5 rounded-full bg-signal-green/70" />
          <span className="ml-2 font-terminal text-xs text-console-muted">queue.log</span>
        </div>
        <p className="font-terminal text-sm text-console-text">
          {typed}
          <span className="ml-0.5 animate-blink">_</span>
        </p>
      </div>

      <div className="mt-10 flex gap-4">
        <Link
          href="/login"
          className="rounded-md bg-signal-green px-6 py-3 font-medium text-console-bg transition hover:opacity-90"
        >
          Start training
        </Link>
        <Link
          href="/leaderboard"
          className="rounded-md border border-console-border px-6 py-3 font-medium text-console-text transition hover:border-signal-green/50"
        >
          View leaderboard
        </Link>
      </div>
    </main>
  );
}
