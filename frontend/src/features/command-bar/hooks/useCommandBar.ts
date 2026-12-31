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

import { type Entry, find } from "../lib/find";

/** Zachowanie paska: otwarcie, wybór strzałkami, wykonanie i powrót fokusu (docs/22-pasek.md §1). */
export function useCommandBar(all: Entry[], otherwise?: (text: string) => Entry) {
  const listId = useId();
  const input = useRef<HTMLInputElement>(null);
  const cameFrom = useRef<HTMLElement | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [text, setText] = useState("");
  const [position, setPosition] = useState(0);

  const found = find(all, text);
  const entries = found.length === 0 && otherwise ? [otherwise(text.trim())] : found;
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
    entry.run();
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
        if (chosen) run(chosen);
      },
      Escape: close,
    };
    const act = keys[event.key];
    if (!act || event.nativeEvent.isComposing) return;
    event.preventDefault();
    act();
  };

  return {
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
      onBlur: () => {
        // why: przejście do innego programu też zabiera fokus, a po powrocie pasek ma czekać.
        if (document.activeElement !== input.current) forget();
      },
      onKeyDown,
    },
  };
}
