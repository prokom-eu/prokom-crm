import { CircleAlert, CircleCheck, CircleDot, Clock } from "lucide-react";

const TONES = {
  ok: { icon: CircleCheck, className: "bg-ok-bg text-ok-text" },
  warn: { icon: Clock, className: "bg-warn-bg text-warn-text" },
  danger: { icon: CircleAlert, className: "bg-danger-bg text-danger-text" },
  neutral: { icon: CircleDot, className: "bg-neutral text-ink" },
};

/** Stan słowem i ikoną: sam kolor nic nie mówi komuś, kto go nie odróżnia. */
export function StatusBadge({ tone, children }: { tone: keyof typeof TONES; children: string }) {
  const { icon: Icon, className } = TONES[tone];
  return (
    <span
      className={`inline-flex max-w-full items-center gap-1.5 rounded-pill px-2.5 py-0.5 text-small font-name ${className}`}
    >
      <Icon aria-hidden className="size-3.5 shrink-0" />
      <span className="min-w-0 wrap-anywhere">{children}</span>
    </span>
  );
}
