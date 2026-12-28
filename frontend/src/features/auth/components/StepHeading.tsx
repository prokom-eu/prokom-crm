import { useEffect, useRef } from "react";

interface Props {
  title: string;
  lead: string;
  /** Dlaczego ktoś widzi ten krok jeszcze raz. */
  notice?: string | undefined;
  /** Gdy krok nie ma pola: fokus nie może zostać na przycisku, którego już nie ma. */
  takesFocus?: boolean;
}

export function StepHeading({ title, lead, notice, takesFocus = false }: Props) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (takesFocus) heading.current?.focus();
  }, [takesFocus]);
  return (
    <div>
      <h1
        ref={heading}
        tabIndex={takesFocus ? -1 : undefined}
        className="text-screen leading-none font-bold"
      >
        {title}
      </h1>
      <p className="mt-3 text-lead text-ink-muted">{lead}</p>
      {notice && (
        <p role="status" className="mt-4 rounded-field bg-warn-bg px-4 py-3 text-warn-text">
          {notice}
        </p>
      )}
    </div>
  );
}
