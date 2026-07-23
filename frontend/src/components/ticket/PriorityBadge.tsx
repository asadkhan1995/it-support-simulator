const PRIORITY_STYLES: Record<string, string> = {
  P1_critical: "bg-signal-red/15 text-signal-red border-signal-red/30",
  P2_high: "bg-signal-amber/15 text-signal-amber border-signal-amber/30",
  P3_medium: "bg-signal-blue/15 text-signal-blue border-signal-blue/30",
  P4_low: "bg-console-muted/15 text-console-muted border-console-border",
};

const PRIORITY_LABELS: Record<string, string> = {
  P1_critical: "P1",
  P2_high: "P2",
  P3_medium: "P3",
  P4_low: "P4",
};

export function PriorityBadge({ priority }: { priority: string }) {
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 font-terminal text-xs font-semibold ${
        PRIORITY_STYLES[priority] || PRIORITY_STYLES.P4_low
      }`}
    >
      {PRIORITY_LABELS[priority] || priority}
    </span>
  );
}
