interface Props {
  title: string;
  lead: string;
  /** Dlaczego ktoś widzi ten krok jeszcze raz. */
  notice?: string | undefined;
}

export function StepHeading({ title, lead, notice }: Props) {
  return (
    <div>
      <h1 className="text-screen leading-none font-bold">{title}</h1>
      <p className="mt-3 text-lead text-ink-muted">{lead}</p>
      {notice && (
        <p role="status" className="mt-4 rounded-field bg-warn-bg px-4 py-3 text-warn-text">
          {notice}
        </p>
      )}
    </div>
  );
}
