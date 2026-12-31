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

import { type Entry, type Filter, isOrder, isScreenFirst } from "../lib/find";
import { type Known, useEntries } from "./useEntries";
import { useSeen } from "./useSeen";

const keyOf = ({ group, id }: Entry) => `${group}/${id}`;

/** Zachowanie paska: otwarcie, wybór strzałkami, wykonanie i powrót fokusu (docs/22-pasek.md §1). */
export function useCommandBar(known: Known) {
  const listId = useId();
  const input = useRef<HTMLInputElement>(null);
  const cameFrom = useRef<HTMLElement | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [text, setText] = useState("");
  const [filter, setFilter] = useState<Filter>("ALL");
  /** Wybrana strzałkami. Pozycja, a nie jej numer: wyniki przychodzą później i przesuwają listę. */
  const [picked, setPicked] = useState<string>();
  /** Każdy ruch unieważnia Enter, który czeka na wyniki. */
  const moves = useRef(0);
  const write = (wanted: string) => {
    setText(wanted);
    pick(undefined);
  };
  const { entries, askFirst, remember, dialog, ...search } = useEntries(known, {
    text,
    filter,
    isOpen,
    write,
  });

  const isInWindow = (element: Element | null) =>
    Boolean(element?.closest(`[data-window="${listId}"]`));
  const chosen = entries.find((entry) => keyOf(entry) === picked) ?? entries[0];
  const isSeen = useSeen(chosen && keyOf(chosen));

  const pick = (entry: Entry | undefined) => {
    moves.current += 1;
    setPicked(entry && keyOf(entry));
  };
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
    pick(undefined);
  };
  const close = () => {
    const back = cameFrom.current;
    if (back?.isConnected) back.focus();
    else input.current?.blur();
    forget();
  };
  const run = (entry: Entry) => {
    // Przykład tylko wpisuje się w pole.
    if (entry.group === "examples") {
      entry.run();
      input.current?.focus();
      return;
    }
    close();
    remember(entry);
    entry.run();
  };
  /** Kto szybko pisze i naciska Enter, chce pierwszego wyniku, a ten jest jeszcze w drodze. */
  const runFirst = async () => {
    moves.current += 1;
    const move = moves.current;
    const first = await askFirst();
    // why: czynność zapisuje się dopiero po Enterze na propozycji, którą ktoś zobaczył.
    if (first && !isOrder(first) && moves.current === move) run(first);
  };
  const move = (step: number) => {
    const from = chosen ? entries.indexOf(chosen) : 0;
    pick(entries[(from + step + entries.length) % entries.length]);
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
        // Przytrzymany klawisz nie jest drugą decyzją.
        if (event.repeat) return;
        if (search.isSearching && !picked && !isScreenFirst(entries, text)) void runFirst();
        else if (chosen && (!isOrder(chosen) || isSeen)) run(chosen);
      },
      Escape: close,
    };
    const act = keys[event.key];
    if (!act || event.nativeEvent.isComposing) return;
    event.preventDefault();
    act();
  };

  return {
    ...search,
    dialog,
    text: text.trim(),
    filter,
    choose: (wanted: Filter) => {
      setFilter(wanted);
      pick(undefined);
      input.current?.focus();
    },
    window: {
      onBlur: ({ currentTarget, relatedTarget }: FocusEvent) => {
        // Tak jak w polu: przejście do innego programu nie zamyka.
        const stays = currentTarget.contains(relatedTarget ?? document.activeElement);
        if (!stays && relatedTarget !== input.current) forget();
      },
      onKeyDown: (event: KeyboardEvent) => {
        if (event.key === "Escape") close();
      },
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
        write(event.target.value);
      },
      onFocus: (event: FocusEvent) => {
        const from = event.relatedTarget;
        if (from instanceof HTMLElement && !isInWindow(from)) cameFrom.current = from;
        setIsOpen(true);
      },
      onBlur: ({ relatedTarget }: FocusEvent) => {
        // why: przejście do innego programu też zabiera fokus, a po powrocie pasek ma czekać.
        if (document.activeElement !== input.current && !isInWindow(relatedTarget)) forget();
      },
      onKeyDown,
    },
  };
}
