import {
  type ChangeEvent,
  type FocusEvent,
  type KeyboardEvent,
  useId,
  useRef,
  useState,
} from "react";
import { flushSync } from "react-dom";

import { useWindowKey } from "@/shared/useWindowKey";

import type { Hit } from "../api";
import { arrange, type Entry, type Filter, find, type Group } from "../lib/find";
import { entriesOf } from "../lib/hits";
import { useHits } from "./useHits";

const RECENT = 3;
const FOUND = new Set<Group>(["recent", "customers", "cases", "drafts"]);

interface Asked {
  /** Ekrany i akcje osoby. */
  known: Entry[];
  /** Co zrobić z tekstem, który ma zostać zapisany. */
  otherwise: ((text: string) => Entry) | undefined;
  go: (address: string) => void;
}

/** Zachowanie paska: otwarcie, wybór strzałkami, wykonanie i powrót fokusu (docs/22-pasek.md §1). */
export function useCommandBar({ known, otherwise, go }: Asked) {
  const listId = useId();
  const input = useRef<HTMLInputElement>(null);
  const cameFrom = useRef<HTMLElement | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [text, setText] = useState("");
  const [filter, setFilter] = useState<Filter>("ALL");
  const [position, setPosition] = useState(0);
  // why: nazwy klientów nie mają zostać w przeglądarce, więc tylko w pamięci, do odświeżenia strony.
  const [recent, setRecent] = useState<Entry[]>([]);
  const { hits, canSearch, isSearching, hasFailed, ask } = useHits(text);

  const listOf = (found: Hit[]) => {
    const wanted = text.trim();
    if (!wanted) return arrange([...recent, ...known], "");
    const saved = otherwise ? [otherwise(wanted)] : [];
    return arrange([...entriesOf(found, go), ...find(known, wanted), ...saved], wanted, filter);
  };
  const entries = listOf(hits);
  const chosen = entries[Math.min(position, entries.length - 1)];

  const open = () => {
    // why: na telefonie pole pojawia się dopiero po otwarciu, a ukryte nie przyjmie fokusu.
    flushSync(() => {
      setIsOpen(true);
    });
    input.current?.focus();
  };
  const forget = () => {
    cameFrom.current = null;
    setIsOpen(false);
    setText("");
    setFilter("ALL");
    setPosition(0);
  };
  const close = () => {
    const back = cameFrom.current;
    if (back?.isConnected) back.focus();
    else input.current?.blur();
    forget();
  };
  const run = (entry: Entry) => {
    close();
    if (FOUND.has(entry.group))
      setRecent((before) => {
        const others = before.filter(({ id }) => id !== entry.id);
        return [{ ...entry, group: "recent" as const }, ...others].slice(0, RECENT);
      });
    entry.run();
  };
  /** Kto szybko pisze i naciska Enter, chce pierwszego wyniku, a ten jest jeszcze w drodze. */
  const runFirst = async () => {
    const wanted = input.current?.value;
    const found = await ask().catch(() => undefined);
    const [first] = listOf(found ?? []);
    if (first && input.current?.value === wanted) run(first);
  };
  const move = (step: number) => {
    const from = chosen ? entries.indexOf(chosen) : 0;
    setPosition((from + step + entries.length) % Math.max(entries.length, 1));
  };

  useWindowKey((event) => {
    const isShortcut = (event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey;
    if (!isShortcut || event.key.toLowerCase() !== "k") return;
    event.preventDefault();
    // Pod otwartym oknem strona jest nieczynna, więc pasek też.
    if (!input.current?.closest("[aria-hidden=true]")) open();
  });
  const onKeyDown = (event: KeyboardEvent) => {
    const keys: Record<string, () => void> = {
      ArrowDown: () => {
        move(1);
      },
      ArrowUp: () => {
        move(-1);
      },
      Enter: () => {
        if (isSearching && position === 0 && chosen?.group !== "screens") void runFirst();
        else if (chosen) run(chosen);
      },
      Escape: close,
    };
    const act = keys[event.key];
    if (!act || event.nativeEvent.isComposing) return;
    event.preventDefault();
    act();
  };

  return {
    canSearch,
    isSearching,
    hasFailed,
    text: text.trim(),
    filter,
    choose: (wanted: Filter) => {
      setFilter(wanted);
      setPosition(0);
      input.current?.focus();
    },
    onLeave: (event: FocusEvent) => {
      const isInside = event.currentTarget.contains(event.relatedTarget);
      if (!isInside && event.relatedTarget !== input.current) forget();
    },
    listId,
    input,
    isOpen,
    entries,
    chosen,
    run,
    open,
    close,
    field: {
      value: text,
      onChange: (event: ChangeEvent<HTMLInputElement>) => {
        setText(event.target.value);
        setPosition(0);
      },
      onFocus: (event: FocusEvent) => {
        if (event.relatedTarget instanceof HTMLElement) cameFrom.current = event.relatedTarget;
        setIsOpen(true);
      },
      onBlur: ({ relatedTarget }: FocusEvent) => {
        const isInWindow = relatedTarget?.closest(`[data-window="${listId}"]`);
        // why: przejście do innego programu też zabiera fokus, a po powrocie pasek ma czekać.
        if (document.activeElement !== input.current && !isInWindow) forget();
      },
      onKeyDown,
    },
  };
}
