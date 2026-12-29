import { type ComponentProps, useId } from "react";

interface Props extends Omit<ComponentProps<"textarea">, "id" | "className"> {
  label: string;
  hint?: string;
}

/** Pole na kilka zdań. Na jeden wiersz jest `Field`. */
export function TextArea({ label, hint, ...textarea }: Props) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-label font-name">
        {label}
      </label>
      <textarea
        rows={4}
        {...textarea}
        id={id}
        aria-describedby={hint ? `${id}-hint` : undefined}
        className="w-full resize-y rounded-field border border-field-line bg-field px-4 py-3 text-lead text-ink"
      />
      {hint && (
        <p id={`${id}-hint`} className="text-small text-ink-muted">
          {hint}
        </p>
      )}
    </div>
  );
}
