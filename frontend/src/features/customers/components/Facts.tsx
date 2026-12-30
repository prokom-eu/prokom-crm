import type { ReactNode } from "react";

/** Nazwa i wartość w jednym wierszu. Puste wartości nie zajmują miejsca. */
export function Facts({ facts }: { facts: { name: string; value: ReactNode }[] }) {
  return (
    <dl className="mt-2">
      {facts
        .filter(({ value }) => Boolean(value))
        .map(({ name, value }) => (
          <div key={name} className="flex gap-3 border-b border-hairline py-2.5 last:border-0">
            <dt className="w-32 shrink-0 text-small text-ink-muted">{name}</dt>
            <dd className="min-w-0 flex-1 tabular-nums">{value}</dd>
          </div>
        ))}
    </dl>
  );
}
