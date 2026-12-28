import { CircleAlert } from "lucide-react";

import { adviceFor } from "../lib/advice";

interface Props {
  error: Error | null;
  /** Inna rada niż przy logowaniu. */
  advice?: (error: Error) => string;
}

export function ErrorNote({ error, advice = adviceFor }: Props) {
  if (!error) return null;
  return (
    <p
      role="alert"
      className="flex items-start gap-2.5 rounded-field bg-danger-bg px-4 py-3 text-danger-text"
    >
      <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
      {advice(error)}
    </p>
  );
}
