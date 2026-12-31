import { PanelLeft } from "lucide-react";
import Link from "next/link";

import { type Area, isAt, OWN_SCREENS, type Screen } from "@/features/menu/lib/screens";
import { Logo } from "@/shared/ui/Logo";
import { Skeleton } from "@/shared/ui/Skeleton";

import { texts } from "../texts";
import { MenuFailed } from "./MenuFailed";

interface Props {
  area: Area | undefined;
  /** Od czego osoba zaczyna dzień. */
  home: Screen;
  pathname: string;
  state: "loading" | "failed" | "ready";
  onToggle: () => void;
  /** Osoba wybrała stronę. */
  onLeave: () => void;
}

/** Biały panel ze stronami wybranego obszaru. */
export function MenuPanel({ area, home, pathname, state, onToggle, onLeave }: Props) {
  return (
    <div className="surface-panel my-1.5 mr-1.5 hidden min-w-0 flex-1 flex-col rounded-card px-3 pt-5 pb-3 group-data-peeking:flex desktop:menu-open:flex">
      <div className="flex items-center justify-between gap-2 pl-2">
        <Logo />
        <button
          type="button"
          aria-label={texts.menu.toggle}
          aria-keyshortcuts="Control+B"
          title={`${texts.menu.toggle} (${texts.menu.toggleKeys})`}
          onClick={onToggle}
          className="press flex size-11 shrink-0 items-center justify-center rounded-pill text-ink-muted"
        >
          <PanelLeft aria-hidden className="size-5" />
        </button>
      </div>
      <div className="mt-6 min-h-0 flex-1 overflow-y-auto">
        {state === "loading" && <Skeleton label={texts.menu.loading} lines={4} />}
        <div className="px-2">
          <MenuFailed />
        </div>
        {state === "ready" && area && (
          <>
            <h2 className="px-2 pb-3 text-heading font-bold tracking-tight">{area.name}</h2>
            <Pages screens={area.items} pathname={pathname} onLeave={onLeave} />
          </>
        )}
        {state === "ready" && !area && (
          <>
            <p className="px-2 pb-4 text-ink-muted">{texts.menu.empty}</p>
            <Pages screens={[home, ...OWN_SCREENS]} pathname={pathname} onLeave={onLeave} />
          </>
        )}
      </div>
    </div>
  );
}

interface PagesProps {
  screens: Pick<Screen, "path" | "label">[];
  pathname: string;
  onLeave: () => void;
}

function Pages({ screens, pathname, onLeave }: PagesProps) {
  return (
    <ul>
      {screens.map(({ path, label }) => (
        <li key={path}>
          <Link
            href={path}
            onClick={onLeave}
            aria-current={isAt(path, pathname) ? "page" : undefined}
            className="flex min-h-11 items-center rounded-field px-3 py-2 font-name -outline-offset-3 wrap-anywhere hover:bg-neutral aria-[current=page]:bg-primary-soft aria-[current=page]:text-primary-text"
          >
            {label}
          </Link>
        </li>
      ))}
    </ul>
  );
}
