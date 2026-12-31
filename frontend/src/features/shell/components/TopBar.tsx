"use client";

import { MessageSquareWarning, Palette, Plus } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { useCapture } from "@/features/capture/components/CaptureProvider";
import { texts as capture } from "@/features/capture/texts";
import { CommandBar } from "@/features/command-bar/components/CommandBar";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { homeOf, isAt, moduleScreens } from "@/features/menu/lib/screens";
import { Notifications } from "@/features/notifications/components/Notifications";
import { Logo } from "@/shared/ui/Logo";

import { texts } from "../texts";

const SHORTCUTS = 4;
const ITEM =
  "press flex min-h-11.5 items-center justify-center gap-2.5 rounded-pill px-3.5 font-name";

export function TopBar({ onFeedback }: { onFeedback: () => void }) {
  const { canCapture, open } = useCapture();
  return (
    <header className="z-10 max-tablet:has-data-open:z-30 flex items-center gap-2 px-4 pt-[calc(1rem+env(safe-area-inset-top))] pb-3 tablet:sticky tablet:top-0 tablet:gap-3 tablet:px-5">
      <span className="mr-auto tablet:hidden">
        <Logo />
      </span>
      <CommandBar
        actions={[
          {
            id: "feedback",
            label: texts.sendFeedback,
            icon: <MessageSquareWarning aria-hidden className="size-5" />,
            run: onFeedback,
          },
        ]}
        // why: tekst, który niczego nie znalazł, jest nową sprawą i nie może przepaść (docs/22 §1).
        otherwise={
          canCapture
            ? (text) => ({
                id: "capture",
                label: capture.newCase(text),
                icon: <Plus aria-hidden className="size-5" />,
                run: () => {
                  open(text);
                },
              })
            : undefined
        }
      >
        <Shortcuts />
      </CommandBar>
      <div className="tablet:surface-glass flex shrink-0 gap-2 rounded-pill tablet:ml-auto tablet:h-14 tablet:gap-0 tablet:p-1">
        {canCapture && (
          <button
            type="button"
            onClick={() => {
              open();
            }}
            className={`${ITEM} bg-primary text-on-primary max-tablet:hidden`}
          >
            <Plus aria-hidden className="size-5" />
            {capture.button}
          </button>
        )}
        <Notifications
          className={`${ITEM} max-tablet:size-11.5 max-tablet:bg-neutral max-tablet:px-0`}
        />
        <button
          type="button"
          onClick={onFeedback}
          className={`${ITEM} max-tablet:size-11.5 max-tablet:bg-neutral max-tablet:px-0`}
        >
          <MessageSquareWarning aria-hidden className="size-5" />
          <span className="max-tablet:sr-only">{texts.feedback}</span>
        </button>
        {/* why: sama ikona, żeby przy 1440 px starczyło miejsca na skróty ekranów. */}
        <Link href="/wyglad" title={texts.appearance} className={`${ITEM} max-tablet:hidden`}>
          <Palette aria-hidden className="size-5" />
          <span className="sr-only">{texts.appearance}</span>
        </Link>
      </div>
    </header>
  );
}

/** Pierwsze ekrany z menu osoby. Okno paska kończy się równo z nimi (docs/22-pasek.md §1). */
function Shortcuts() {
  const pathname = usePathname();
  const { data: menu } = useMenu();
  const screens = moduleScreens(menu)
    .filter(({ path }) => path !== homeOf(menu).path)
    .slice(0, SHORTCUTS);
  if (screens.length === 0) return null;
  return (
    <nav
      aria-label={texts.shortcuts}
      className="surface-glass hidden h-14 max-w-3/5 shrink-0 rounded-pill p-1 @3xl:block"
    >
      <ul className="flex">
        {screens.map(({ path, label }) => (
          <li key={path} className="min-w-0">
            <Link
              href={path}
              aria-current={isAt(path, pathname) ? "page" : undefined}
              className={`${ITEM} aria-[current=page]:bg-selected aria-[current=page]:text-primary-text`}
            >
              <span className="truncate">{label}</span>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
