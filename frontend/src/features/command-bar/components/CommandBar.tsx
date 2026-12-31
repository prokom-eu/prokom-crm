"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import type { ReactNode } from "react";

import { ScreenIcon } from "@/features/menu/components/ScreenIcon";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { screensOf } from "@/features/menu/lib/screens";
import { Button } from "@/shared/ui/Button";

import { useCommandBar } from "../hooks/useCommandBar";
import type { Entry } from "../lib/find";
import { texts } from "../texts";
import { optionId, Results } from "./Results";

interface Props {
  actions: Omit<Entry, "group">[];
  /** Zapis tekstu jako nowej sprawy. Jest zawsze na końcu, więc nic nie przepada. */
  otherwise?: ((text: string) => Omit<Entry, "group">) | undefined;
  /** Skróty obok pola. Okno wyników sięga do ich końca. */
  children?: ReactNode;
}

/** Pasek u góry: klienci, sprawy, szkice, ekrany i proste akcje (docs/22-pasek.md). */
export function CommandBar({ actions, otherwise, children }: Props) {
  const router = useRouter();
  const { data: menu } = useMenu();
  const screens = screensOf(menu).map<Entry>((screen) => ({
    id: screen.path,
    group: "screens",
    label: screen.label,
    detail: screen.area?.name,
    icon: <ScreenIcon screen={screen} className="size-5" />,
    run: () => {
      router.push(screen.path);
    },
  }));
  const bar = useCommandBar({
    known: [...screens, ...actions.map<Entry>((action) => ({ ...action, group: "actions" }))],
    otherwise: otherwise && ((text) => ({ ...otherwise(text), group: "capture" })),
    go: (address) => {
      router.push(address);
    },
  });
  const { listId, input, isOpen, chosen, canSearch, open, close, field } = bar;
  const label = canSearch ? texts.searchLabel : texts.label;

  return (
    <>
      {bar.dialog}
      {isOpen && (
        // why: zamyka dopiero kliknięcie. Gdyby tło znikało wcześniej, dotknięcie trafiłoby w to, co pod nim.
        <div
          aria-hidden
          onMouseDown={(event) => {
            event.preventDefault();
          }}
          onClick={close}
          className="fixed inset-0 bg-scrim"
        />
      )}
      <Button
        tone="neutral"
        size="icon"
        aria-label={canSearch ? texts.searchOpen : texts.open}
        onClick={open}
        className="tablet:hidden"
      >
        <Search aria-hidden className="size-5" />
      </Button>
      <div
        data-open={isOpen ? true : undefined}
        className="@container relative max-w-260 min-w-0 flex-1 max-tablet:hidden max-tablet:data-open:fixed max-tablet:data-open:inset-x-3 max-tablet:data-open:top-[calc(0.75rem+env(safe-area-inset-top))] max-tablet:data-open:block"
      >
        <div className="flex gap-3">
          <label
            className={`flex h-14 min-w-0 flex-1 items-center gap-3 rounded-pill px-5 outline-primary-text has-focus-visible:outline-2 ${isOpen ? "bg-panel" : "surface-glass"}`}
          >
            <Search aria-hidden className="size-5 shrink-0" />
            <input
              ref={input}
              role="combobox"
              aria-label={label}
              aria-expanded={isOpen}
              aria-controls={isOpen ? listId : undefined}
              aria-autocomplete="list"
              aria-activedescendant={
                isOpen && chosen ? optionId(listId, bar.entries, chosen) : undefined
              }
              autoComplete="off"
              enterKeyHint="go"
              placeholder={label}
              {...field}
              className="h-full min-w-0 flex-1 bg-transparent text-lead text-ellipsis outline-none"
            />
            <span
              aria-hidden
              className="hidden shrink-0 rounded-icon border border-hairline bg-field px-2.5 py-1 text-caption font-name @md:block"
            >
              {texts.shortcut}
            </span>
          </label>
          {/* why: przed skrótami, żeby Tab z pola prowadził do filtrów, a nie zamykał okna. */}
          {isOpen && <Results bar={bar} label={label} />}
          {children}
        </div>
      </div>
    </>
  );
}
