"use client";

import { ArrowDown, ArrowUp, CornerDownLeft } from "lucide-react";
import { type ReactNode, useEffect, useRef } from "react";

import type { Entry } from "../lib/find";
import { texts } from "../texts";

interface Props {
  id: string;
  entries: Entry[];
  chosen: Entry | undefined;
  onChoose: (entry: Entry) => void;
}

export const optionId = (listId: string, entry: Entry) => `${listId}-${entry.id}`;

/** Okno pod paskiem. Fokus zostaje w polu, więc nic tu nie bierze go do siebie. */
export function Results({ id, entries, chosen, onChoose }: Props) {
  const groups = (["screens", "actions", "capture"] as const)
    .map((group) => ({ group, inside: entries.filter((entry) => entry.group === group) }))
    .filter(({ inside }) => inside.length > 0);
  return (
    <div
      role="presentation"
      onMouseDown={(event) => {
        // why: kliknięcie w okno zabrałoby fokus polu i zamknęło okno, zanim zadziała wybór.
        event.preventDefault();
      }}
      className="surface-window appear absolute inset-x-0 top-full mt-2.5 flex max-h-[calc(100dvh-7rem)] flex-col rounded-card p-2.5"
    >
      {entries.length === 0 ? (
        <p role="status" className="px-3.5 py-5 text-ink-muted">
          {texts.nothing}
        </p>
      ) : (
        <div id={id} role="listbox" aria-label={texts.label} className="min-h-0 overflow-y-auto">
          {groups.map(({ group, inside }) => (
            <div key={group} role="group" aria-label={texts.groups[group]} className="pb-1.5">
              <p aria-hidden className="px-3.5 pt-2 pb-1.5 text-small font-name text-ink-muted">
                {texts.groups[group]}
              </p>
              {inside.map((entry) => (
                <Option
                  key={entry.id}
                  id={optionId(id, entry)}
                  entry={entry}
                  isChosen={entry === chosen}
                  onChoose={onChoose}
                />
              ))}
            </div>
          ))}
        </div>
      )}
      <Keys />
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
        className="flex size-10 shrink-0 items-center justify-center rounded-icon bg-neutral group-aria-selected:text-primary-text"
      >
        {entry.icon}
      </span>
      <span className="min-w-0 flex-1 wrap-anywhere">
        <span className="block font-name">{entry.label}</span>
        {entry.detail && <span className="block text-small text-ink-muted">{entry.detail}</span>}
      </span>
      <span
        aria-hidden
        className="hidden items-center gap-2 pr-1.5 text-small font-name text-ink-muted tablet:group-aria-selected:flex"
      >
        {texts.go}
        <CornerDownLeft className="size-4" />
      </span>
    </div>
  );
}

function Key({ children }: { children: ReactNode }) {
  return (
    <span className="flex h-7 min-w-7 items-center justify-center rounded-icon border border-hairline px-2 text-caption font-name text-ink">
      {children}
    </span>
  );
}

function Keys() {
  return (
    <p
      aria-hidden
      className="mt-1 hidden items-center gap-1.5 border-t border-hairline px-3 pt-3 pb-1 text-small text-ink-muted tablet:flex"
    >
      <Key>
        <ArrowUp className="size-3.5" />
      </Key>
      <Key>
        <ArrowDown className="size-3.5" />
      </Key>
      <span className="mr-3.5">{texts.keys.choose}</span>
      <Key>Enter</Key>
      <span className="mr-3.5">{texts.keys.run}</span>
      <Key>Esc</Key>
      <span>{texts.keys.close}</span>
    </p>
  );
}
