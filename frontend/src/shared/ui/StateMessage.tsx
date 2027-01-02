import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

interface Props {
  icon: LucideIcon;
  title: string;
  /** Co zrobić dalej, a nie sam opis kłopotu. */
  text: string;
  actions?: ReactNode;
  /** Gdy to cała strona, a nie jej część. */
  isPageTitle?: boolean;
}

/** Pusty ekran, błąd, brak sieci albo brak prawa (docs/17-wyglad.md §5). */
export function StateMessage({ icon: Icon, title, text, actions, isPageTitle }: Props) {
  const Title = isPageTitle ? "h1" : "h2";
  return (
    <section className="surface-card flex min-w-0 flex-col items-center rounded-card px-6 py-9 text-center wrap-anywhere">
      <span className="flex size-19 items-center justify-center rounded-card bg-primary-soft text-primary-text">
        <Icon aria-hidden className="size-9" strokeWidth={1.8} />
      </span>
      <Title className="mt-4.5 text-title leading-tight font-bold tracking-tight">{title}</Title>
      <p className="mt-2 max-w-90 text-ink-muted">{text}</p>
      {actions && <div className="mt-4.5 flex flex-wrap justify-center gap-2.5">{actions}</div>}
    </section>
  );
}
