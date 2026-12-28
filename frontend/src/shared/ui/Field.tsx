import { clsx } from "clsx";
import { CircleAlert } from "lucide-react";
import { type ComponentProps, type ReactNode, useId } from "react";

interface Props extends Omit<ComponentProps<"input">, "id" | "className"> {
  label: string;
  hint?: string | undefined;
  /** Co poprawić. Pojawia się przy polu, a nie tylko u góry ekranu. */
  error?: string | undefined;
  /** Kod z telefonu: duże cyfry na środku. */
  code?: boolean;
  /** Przycisk obok pola, np. „Pokaż hasło”. */
  aside?: ReactNode;
}

export function Field({ label, hint, error, code, aside, ...input }: Props) {
  const id = useId();
  const noteId = `${id}-note`;
  const note = error ?? hint;
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-label font-name">
        {label}
      </label>
      <div className="flex gap-2">
        <input
          {...input}
          id={id}
          aria-invalid={error ? true : undefined}
          aria-describedby={note ? noteId : undefined}
          className={clsx(
            "w-full min-w-0 rounded-field border bg-field text-ink",
            error ? "border-danger-text" : "border-field-line",
            code
              ? "h-17 px-4 text-center text-figure font-name tracking-[0.22em] tabular-nums"
              : "h-13 px-4 text-lead",
          )}
        />
        {aside}
      </div>
      {note && (
        <p
          id={noteId}
          className={clsx(
            "flex items-start gap-1.5 text-small",
            error ? "text-danger-text" : "text-ink-muted",
          )}
        >
          {error && <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />}
          {note}
        </p>
      )}
    </div>
  );
}
