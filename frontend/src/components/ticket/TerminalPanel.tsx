"use client";

import { useRef, useState } from "react";
import { terminalApi } from "@/lib/api";

interface Line {
  command: string;
  output: string;
}

export function TerminalPanel({ ticketId }: { ticketId: string }) {
  const [lines, setLines] = useState<Line[]>([]);
  const [input, setInput] = useState("");
  const [running, setRunning] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const runCommand = async () => {
    const command = input.trim();
    if (!command || running) return;
    setInput("");
    setRunning(true);
    try {
      const res = await terminalApi.execute(ticketId, command);
      setLines((prev) => [...prev, { command, output: res.data.output }]);
      setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
    } catch {
      setLines((prev) => [...prev, { command, output: "error: command failed to execute" }]);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="flex h-80 flex-col rounded-lg border border-console-border bg-black/60">
      <div className="flex items-center gap-1.5 border-b border-console-border px-3 py-2">
        <span className="h-2.5 w-2.5 rounded-full bg-signal-red/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-signal-amber/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-signal-green/70" />
        <span className="ml-2 font-terminal text-xs text-console-muted">terminal</span>
      </div>
      <div className="flex-1 overflow-y-auto p-3 font-terminal text-xs text-signal-green">
        {lines.map((l, i) => (
          <div key={i} className="mb-2">
            <p className="text-console-text">
              <span className="text-signal-green">$</span> {l.command}
            </p>
            <pre className="whitespace-pre-wrap text-console-muted">{l.output}</pre>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <div className="flex items-center border-t border-console-border px-3 py-2">
        <span className="mr-2 font-terminal text-xs text-signal-green">$</span>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && runCommand()}
          placeholder="ipconfig /all"
          disabled={running}
          className="flex-1 bg-transparent font-terminal text-xs text-console-text outline-none placeholder:text-console-muted/50"
        />
      </div>
    </div>
  );
}
