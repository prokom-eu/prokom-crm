import { PanelLeft } from "lucide-react";
import Link from "next/link";

import { AreaIcon } from "@/features/menu/components/ScreenIcon";
import type { Area, AreaCode } from "@/features/menu/lib/screens";

import { texts } from "../texts";

interface Props {
  areas: Area[];
  current: AreaCode | undefined;
  onChoose: (area: AreaCode) => void;
  onExpand: () => void;
  personName: string | undefined;
}

/** Wąska szyna: obszary, a na dole własne konto. */
export function AreaRail({ areas, current, onChoose, onExpand, personName }: Props) {
  return (
    <div className="flex w-22.5 shrink-0 flex-col pt-4.5 pb-4">
      <button
        type="button"
        aria-label={texts.menu.expand}
        title={`${texts.menu.expand} (${texts.menu.toggleKeys})`}
        onClick={onExpand}
        className="press mx-auto flex size-11 shrink-0 items-center justify-center rounded-pill group-data-peeking:invisible desktop:menu-open:invisible"
      >
        <PanelLeft aria-hidden className="size-5" />
      </button>
      <ul className="flex min-h-0 flex-1 flex-col gap-0.5 overflow-x-hidden overflow-y-auto py-4.5 pl-1.5">
        {areas.map(({ code, name }) => (
          <li key={code}>
            <button
              type="button"
              aria-pressed={code === current}
              onClick={() => {
                onChoose(code);
              }}
              className="flex min-h-16 w-full flex-col items-center justify-center gap-1.5 rounded-l-row pr-1.5 text-caption font-name -outline-offset-3 aria-pressed:surface-tab"
            >
              <AreaIcon code={code} className="size-5.5" />
              {name}
            </button>
          </li>
        ))}
      </ul>
      <Link
        href="/konto"
        aria-label={texts.account}
        title={personName ?? texts.account}
        className="press mx-auto flex size-12.5 shrink-0 items-center justify-center rounded-pill bg-on-primary text-lead font-bold text-primary-deep"
      >
        {personName?.charAt(0)}
      </Link>
    </div>
  );
}
