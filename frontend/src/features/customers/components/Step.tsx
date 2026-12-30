import type { ReactNode } from "react";

import { Card } from "@/shared/ui/Card";

interface Props {
  number: number;
  title: string;
  text: string;
  children: ReactNode;
}

/** Jeden krok długiego formularza: numer, o co pytamy i pola. */
export function Step({ number, title, text, children }: Props) {
  return (
    <Card>
      <div className="flex gap-3.5">
        <span
          aria-hidden
          className="flex size-9 shrink-0 items-center justify-center rounded-pill bg-primary-soft font-name text-primary-text"
        >
          {number}
        </span>
        <div className="min-w-0">
          <h2 className="text-heading font-bold">{title}</h2>
          <p className="mt-1 text-small text-ink-muted">{text}</p>
        </div>
      </div>
      <div className="mt-5 flex flex-col gap-4.5">{children}</div>
    </Card>
  );
}
