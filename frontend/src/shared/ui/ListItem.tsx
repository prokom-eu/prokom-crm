import type { LucideIcon } from "lucide-react";
import Link from "next/link";
import type { MouseEvent, ReactNode } from "react";

interface Props {
  title: string;
  detail?: string;
  icon?: LucideIcon;
  /** Po prawej, np. znacznik stanu. */
  aside?: ReactNode;
  href?: string | undefined;
  /** Osoba idzie pod `href`. */
  onLeave?: ((event: MouseEvent) => void) | undefined;
}

export function ListItem({ title, detail, icon: Icon, aside, href, onLeave }: Props) {
  const content = (
    <>
      {Icon && (
        <span className="flex size-10 shrink-0 items-center justify-center rounded-icon bg-primary-soft text-primary-text">
          <Icon aria-hidden className="size-5" />
        </span>
      )}
      <span className="min-w-0 flex-1 wrap-anywhere">
        <span className="block font-name">{title}</span>
        {detail && <span className="block text-small text-ink-muted">{detail}</span>}
      </span>
      {aside && <span className="max-w-1/2 shrink-0">{aside}</span>}
    </>
  );
  const layout = "flex min-h-14 items-center gap-3.5 py-2.5";
  return (
    <li className="border-b border-hairline last:border-0">
      {href ? (
        <Link
          href={href}
          {...(onLeave && { onClick: onLeave })}
          className={`${layout} rounded-field`}
        >
          {content}
        </Link>
      ) : (
        <div className={layout}>{content}</div>
      )}
    </li>
  );
}
