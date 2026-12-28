/** Liczba z podpisem, np. „11, U klienta”. Wartość przychodzi gotowa: ekran niczego nie liczy. */
export function Stat({ value, label, hint }: { value: string; label: string; hint?: string }) {
  return (
    <dl className="flex min-w-0 flex-col wrap-anywhere">
      <dt className="order-2 font-name">{label}</dt>
      <dd className="order-1 text-figure leading-tight whitespace-nowrap font-bold tracking-tight tabular-nums">
        {value}
      </dd>
      {hint && <dd className="order-3 text-small text-ink-muted">{hint}</dd>}
    </dl>
  );
}
