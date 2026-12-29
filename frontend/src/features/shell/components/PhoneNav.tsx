"use client";

import { Ellipsis, House } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { ScreenIcon } from "@/features/menu/components/ScreenIcon";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { isAt, moduleScreens, START } from "@/features/menu/lib/screens";

import { texts } from "../texts";

const FROM_MENU = 2;

/** Pasek na dole telefonu: start, dwa pierwsze ekrany osoby i reszta pod „Więcej”. */
export function PhoneNav() {
  const { data: menu } = useMenu();
  const screens = moduleScreens(menu)
    .filter(({ path }) => path !== START.path)
    .slice(0, FROM_MENU);
  return (
    <nav
      aria-label={texts.phone.title}
      className="surface-glass fixed inset-x-3 bottom-[calc(0.75rem+env(safe-area-inset-bottom))] z-20 rounded-pill p-1 tablet:hidden"
    >
      <ul className="flex">
        <Tab path={START.path} label={texts.phone.start}>
          <House aria-hidden className="size-5" />
        </Tab>
        {screens.map((screen) => (
          <Tab key={screen.path} path={screen.path} label={screen.label}>
            <ScreenIcon screen={screen} className="size-5" />
          </Tab>
        ))}
        <Tab path="/wiecej" label={texts.phone.more}>
          <Ellipsis aria-hidden className="size-5" />
        </Tab>
      </ul>
    </nav>
  );
}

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
