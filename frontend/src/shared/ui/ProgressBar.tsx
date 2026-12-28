export function ProgressBar({ label, value }: { label: string; value: number }) {
  const percent = Math.min(100, Math.max(0, Math.round(value)));
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={percent}
      className="h-3 overflow-hidden rounded-pill bg-track"
    >
      <div
        className="h-full rounded-pill bg-primary-text"
        style={{ width: `${String(percent)}%` }}
      />
    </div>
  );
}
