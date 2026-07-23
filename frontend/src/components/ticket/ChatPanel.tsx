"use client";

import { useEffect, useRef, useState } from "react";
import { chatApi, ChatMessageOut } from "@/lib/api";

export function ChatPanel({ ticketId, employeeName }: { ticketId: string; employeeName: string }) {
  const [messages, setMessages] = useState<ChatMessageOut[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatApi.history(ticketId).then((res) => setMessages(res.data));
  }, [ticketId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    const content = input.trim();
    if (!content || sending) return;
    setInput("");
    setSending(true);
    setMessages((prev) => [
      ...prev,
      { id: `temp-${Date.now()}`, sender: "engineer", content, created_at: new Date().toISOString() },
    ]);
    try {
      await chatApi.send(ticketId, content);
      // Re-fetch full history so the engineer message + AI reply are both accurate and in order
      const history = await chatApi.history(ticketId);
      setMessages(history.data);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-96 flex-col rounded-lg border border-console-border bg-console-panel">
      <div className="border-b border-console-border px-4 py-2.5">
        <p className="text-sm font-medium">{employeeName}</p>
        <p className="text-xs text-console-muted">typically replies within a few minutes</p>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <p className="text-sm text-console-muted">Say hello to open the conversation.</p>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.sender === "engineer" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[75%] rounded-lg px-3 py-2 text-sm ${
                m.sender === "engineer"
                  ? "bg-signal-green/15 text-console-text"
                  : "bg-console-panelAlt text-console-text"
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <div className="flex items-center gap-2 border-t border-console-border p-3">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Type a message..."
          disabled={sending}
          className="flex-1 rounded-md border border-console-border bg-console-panelAlt px-3 py-2 text-sm outline-none focus:border-signal-green"
        />
        <button
          onClick={send}
          disabled={sending}
          className="rounded-md bg-signal-green px-4 py-2 text-sm font-medium text-console-bg transition hover:opacity-90 disabled:opacity-50"
        >
          {sending ? "..." : "Send"}
        </button>
      </div>
    </div>
  );
}
