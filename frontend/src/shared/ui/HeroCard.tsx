import type { ReactNode } from "react";

interface Props {
  eyebrow?: string;
  title: string;
  text?: string;
  /** Licznik albo inna rzecz po prawej. */
  aside?: ReactNode;
  actions?: ReactNode;
}

/** Karta główna: to, co trzeba zrobić teraz. Jedna na ekran (docs/17-wyglad.md §1). */
export function HeroCard({ eyebrow, title, text, aside, actions }: Props) {
  return (
    <section className="surface-hero flex min-w-0 flex-col gap-6 rounded-card p-6 wrap-anywhere tablet:p-8.5">
      <div className="flex flex-wrap items-start justify-between gap-6">
        <div className="min-w-0 flex-1 basis-64">
          {eyebrow && <p className="text-label font-name">{eyebrow}</p>}
          <h2 className="mt-1 text-display leading-tight font-bold tracking-tight">{title}</h2>
          {text && <p className="mt-3.5 text-lead text-on-primary-muted">{text}</p>}
        </div>
        {aside}
      </div>
      {actions && <div className="flex flex-wrap gap-2.5">{actions}</div>}
    </section>
  );
}
