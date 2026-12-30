import type { ReactNode } from "react";

import { Card } from "@/shared/ui/Card";

interface Props {
  title: string;
  /** Co napisać, gdy nic tu nie ma. */
  none?: string;
  add?: ReactNode;
  children: ReactNode[];
}

export const WorkSection = ({ title, none, add, children }: Props) => (
  <Card>
    <div className="flex flex-wrap items-center justify-between gap-x-4">
      <h2 className="text-heading font-bold">{title}</h2>
      {add}
    </div>
    {children.length === 0 ? (
      <p className="mt-1.5 text-ink-muted">{none}</p>
    ) : (
      <ul aria-label={title}>{children}</ul>
    )}
  </Card>
);
