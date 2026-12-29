interface Props {
  title: string;
  lead?: string | undefined;
}

export function ScreenHeading({ title, lead }: Props) {
  return (
    <div className="min-w-0 wrap-anywhere">
      <h1 className="text-screen leading-none font-bold">{title}</h1>
      {lead && <p className="mt-3 text-lead text-ink-muted">{lead}</p>}
    </div>
  );
}
