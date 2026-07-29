export default function ScoreBadge({ label, score }: { label: string; score: number | null | undefined }) {
  const value = score ?? null;
  const color =
    value === null ? "text-muted" : value >= 75 ? "text-good" : value >= 50 ? "text-warn" : "text-bad";

  return (
    <div className="card flex flex-col items-center justify-center py-5">
      <span className={`font-mono text-3xl font-medium ${color}`}>
        {value !== null ? value.toFixed(0) : "—"}
      </span>
      <span className="text-muted text-xs mt-1 uppercase tracking-wide">{label}</span>
    </div>
  );
}
