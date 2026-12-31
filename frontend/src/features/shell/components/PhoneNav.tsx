"use client";

import { Ellipsis, House, Plus } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { useCapture } from "@/features/capture/components/CaptureProvider";
import { texts as capture } from "@/features/capture/texts";
import { ScreenIcon } from "@/features/menu/components/ScreenIcon";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { isAt, homeOf, moduleScreens, type Screen } from "@/features/menu/lib/screens";

import { texts } from "../texts";

const FROM_MENU = 2;

/** Pasek na dole telefonu: „Dziś” albo start, dwa pierwsze ekrany osoby, reszta pod „Więcej”, a w środku zapis. */
export function PhoneNav() {
  const { data: menu } = useMenu();
  const { canCapture, open } = useCapture();
  const home = homeOf(menu);
  const screens = moduleScreens(menu)
    .filter(({ path }) => path !== home.path)
    .slice(0, FROM_MENU);
  return (
    <nav
      aria-label={texts.phone.title}
      className="surface-glass fixed inset-x-3 bottom-[calc(0.75rem+env(safe-area-inset-bottom))] z-20 rounded-pill p-1 tablet:hidden"
    >
      <ul className="flex">
        <Tab path={home.path} label={home.label}>
          <House aria-hidden className="size-5" />
        </Tab>
        {screens.slice(0, 1).map((screen) => (
          <ScreenTab key={screen.path} screen={screen} />
        ))}
        {canCapture && (
          <li className="flex flex-1 justify-center">
            <button
              type="button"
              aria-label={capture.title}
              onClick={() => {
                open();
              }}
              className="press -mt-4 flex size-16 items-center justify-center rounded-pill bg-primary text-on-primary"
            >
              <Plus aria-hidden className="size-7" />
            </button>
          </li>
        )}
        {screens.slice(1).map((screen) => (
          <ScreenTab key={screen.path} screen={screen} />
        ))}
        <Tab path="/wiecej" label={texts.phone.more}>
          <Ellipsis aria-hidden className="size-5" />
        </Tab>
      </ul>
    </nav>
  );
}

const ScreenTab = ({ screen }: { screen: Screen }) => (
  <Tab path={screen.path} label={screen.label}>
    <ScreenIcon screen={screen} className="size-5" />
  </Tab>
);

function Tab({ path, label, children }: { path: string; label: string; children: ReactNode }) {
  const isCurrent = isAt(path, usePathname());
  return (
    <li className="min-w-0 flex-1">
      <Link
        href={path}
        aria-current={isCurrent ? "page" : undefined}
        className="flex min-h-14 flex-col items-center justify-center gap-1 rounded-pill px-1 text-caption font-name aria-[current=page]:bg-selected aria-[current=page]:text-primary-text"
      >
        {children}
        <span className="max-w-full truncate">{label}</span>
      </Link>
    </li>
  );
}
