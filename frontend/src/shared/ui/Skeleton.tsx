interface Props {
  /** Co się wczytuje, dla czytnika ekranu: „Wczytuję oferty”. */
  label: string;
  lines?: number;
}

export function Skeleton({ label, lines = 1 }: Props) {
  return (
    <div role="status" className="flex flex-col gap-3">
      <span className="sr-only">{label}</span>
      {Array.from({ length: lines }, (_, line) => (
        <span key={line} aria-hidden className="shimmer h-13 rounded-field bg-track" />
      ))}
    </div>
  );
}
