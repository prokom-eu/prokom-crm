"use client";

import { CornerDownLeft } from "lucide-react";
import { useEffect, useRef } from "react";

import type { useCommandBar } from "../hooks/useCommandBar";
import { type Entry, isOrder } from "../lib/find";
import { useSettled } from "@/shared/useSettled";

import { texts } from "../texts";
import { Keys } from "./Keys";

type CommandBarState = ReturnType<typeof useCommandBar>;

/** Numer, a nie treść: `id` elementu nie może mieć spacji. */
export const optionId = (listId: string, entries: Entry[], entry: Entry) =>
  `${listId}-${String(entries.indexOf(entry))}`;

/** Okno pod paskiem. Fokus zostaje w polu, więc wybór wyniku nie bierze go do siebie. */
export function Results({ bar, label }: { bar: CommandBarState; label: string }) {
  const { listId, entries, chosen, text, canSearch, isSearching } = bar;
  const groups = [...new Set(entries.map(({ group }) => group))].map((group) => ({
    group,
    inside: entries.filter((entry) => entry.group === group),
  }));
  return (
    <div
      role="presentation"
      data-window={listId}
      onMouseDown={(event) => {
        // why: kliknięcie w okno zabrałoby fokus polu i zamknęło okno, zanim zadziała wybór.
        event.preventDefault();
      }}
      {...bar.window}
      className="surface-window appear absolute inset-x-0 top-full mt-2.5 flex max-h-[calc(100dvh-7rem)] flex-col rounded-card p-2.5"
    >
      {canSearch && text && <Filters bar={bar} />}
      {entries.length > 0 && (
        <div
          id={listId}
          role="listbox"
          aria-label={label}
          aria-busy={isSearching}
          className="min-h-0 overflow-y-auto"
        >
          {groups.map(({ group, inside }) => (
            <div key={group} role="group" aria-label={texts.groups[group]} className="pb-1.5">
              <p aria-hidden className="px-3.5 pt-2 pb-1.5 text-small font-name text-ink-muted">
                {texts.groups[group]}
              </p>
              {inside.map((entry) => (
                <Option
                  key={entry.id}
                  id={optionId(listId, entries, entry)}
                  entry={entry}
                  isChosen={entry === chosen}
                  onChoose={(wanted) => {
                    if (bar.mayTap(wanted)) bar.run(wanted);
                  }}
                />
              ))}
            </div>
          ))}
        </div>
      )}
      <Message bar={bar} />
      <Keys />
    </div>
  );
}

/** Zamontowane stale, żeby czytnik ekranu powiedział o zmianie. */
function Message({ bar }: { bar: CommandBarState }) {
  const { entries, canSearch, failed, text: wanted } = bar;
  // Szybka odpowiedź nie potrzebuje komunikatu, a okno nie skacze przy każdej literze.
  const isSlow = useSettled(bar.isSearching, SLOW_MS) && bar.isSearching;
  const nothing = canSearch ? texts.nothingFound : texts.nothing;
  const text =
    (isSlow && texts.searching) ||
    (failed && texts.failed[failed]) ||
    (!bar.isSearching && entries.length === 0 && nothing);
  const count = !bar.isSearching && wanted ? texts.count(entries.length) : null;
  return (
    <p role="status" className={text ? "px-3.5 py-2 text-small text-ink-muted" : "sr-only"}>
      {text || count}
    </p>
  );
}

const SLOW_MS = 300;
const FILTERS = ["ALL", "actions", "customers", "cases", "drafts", "screens"] as const;

function Filters({ bar }: { bar: CommandBarState }) {
  return (
    <div role="group" aria-label={texts.filter} className="flex flex-wrap gap-1.5 px-1 pt-1 pb-1.5">
      {FILTERS.map((one) => (
        <button
          key={one}
          type="button"
          aria-pressed={bar.filter === one}
          onClick={() => {
            bar.choose(one);
          }}
          className="press min-h-11 rounded-pill bg-neutral px-3.5 text-label font-name aria-pressed:bg-primary aria-pressed:text-on-primary"
        >
          {one === "ALL" ? texts.all : texts.groups[one]}
        </button>
      ))}
    </div>
  );
}

interface OptionProps {
  id: string;
  entry: Entry;
  isChosen: boolean;
  onChoose: (entry: Entry) => void;
}

function Option({ id, entry, isChosen, onChoose }: OptionProps) {
  const element = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (isChosen) element.current?.scrollIntoView({ block: "nearest" });
  }, [isChosen]);
  return (
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/interactive-supports-focus -- why: klawiaturę obsługuje pole paska (wzorzec combobox), a fokus z niego nie wychodzi.
    <div
      ref={element}
      id={id}
      role="option"
      aria-selected={isChosen}
      onClick={() => {
        onChoose(entry);
      }}
      className="group flex min-h-14.5 cursor-pointer items-center gap-3.5 rounded-row px-2.5 py-2 hover:bg-neutral aria-selected:bg-primary-soft"
    >
      <span
        aria-hidden
        className={`flex size-10 shrink-0 items-center justify-center rounded-icon ${isOrder(entry) ? "bg-primary text-on-primary" : "bg-neutral group-aria-selected:text-primary-text"}`}
      >
        {entry.icon}
      </span>
      <span className="min-w-0 flex-1 wrap-anywhere">
        <span className="block font-name">{entry.label}</span>
        {entry.detail && <span className="block text-small text-ink-muted">{entry.detail}</span>}
      </span>
      <span
        // Otwarcie jest oczywiste. Resztę mówimy też czytnikowi i na telefonie: zapisze czy zapyta.
        aria-hidden={entry.verb ? undefined : true}
        className={`hidden items-center gap-2 pr-1.5 text-small font-name text-ink-muted ${entry.verb ? "group-aria-selected:flex" : "tablet:group-aria-selected:flex"}`}
      >
        {entry.verb ?? texts.go}
        <CornerDownLeft className="size-4" />
      </span>
    </div>
  );
}
