import Link from "next/link";

import type { Screen } from "../lib/screens";
import { ScreenIcon } from "./ScreenIcon";

/** Ekrany jako duże kafle: na telefonie w dwóch kolumnach. */
export function ScreenTiles({ screens }: { screens: Screen[] }) {
  return (
    <ul className="grid grid-cols-2 gap-2.5 tablet:grid-cols-3 desktop:grid-cols-4">
      {screens.map((screen) => (
        <li key={screen.path}>
          <Link
            href={screen.path}
            className="press surface-card flex h-full min-h-23 flex-col justify-between gap-3 rounded-card p-4.5 text-lead font-name wrap-anywhere"
          >
            <ScreenIcon screen={screen} className="size-6 text-primary-text" />
            {screen.label}
          </Link>
        </li>
      ))}
    </ul>
  );
}
