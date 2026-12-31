import type { Hit, Proposal } from "../api";
import { arrange, type Entry, type Filter, find } from "../lib/find";
import { entriesOf } from "../lib/hits";
import { ordersOf } from "../lib/orders";
import { useBeginning } from "./useBeginning";
import { useHits } from "./useHits";
import { useOrders } from "./useOrders";
import { useRecent } from "./useRecent";

export interface Known {
  /** Ekrany i akcje osoby. */
  known: Entry[];
  /** Co zrobić z tekstem, który ma zostać zapisany. */
  otherwise: ((text: string) => Entry) | undefined;
  go: (address: string) => void;
}

interface Typed {
  text: string;
  filter: Filter;
  isOpen: boolean;
  write: (text: string) => void;
}

/** Co jest w oknie paska przy tym tekście. */
export function useEntries({ known, otherwise, go }: Known, typed: Typed) {
  const { text, filter, isOpen, write } = typed;
  const { recent, remember } = useRecent();
  const { hits, proposals, ask, ...search } = useHits(text);
  const { doing, dialog } = useOrders({ text, write, go });
  const beginning = useBeginning({ isOpen: isOpen && search.canSearch, go, write });
  const listOf = (found: { hits: Hit[]; proposals: Proposal[] }) => {
    const wanted = text.trim();
    // Kto może szukać, znajdzie ekran po nazwie. Dla innych pasek to lista ekranów.
    if (!wanted) return arrange([...recent, ...(search.canSearch ? beginning : known)], "");
    const saved = otherwise ? [otherwise(wanted)] : [];
    return arrange(
      [
        ...ordersOf(found.proposals, wanted, doing),
        ...entriesOf(found.hits, go),
        ...find(known, wanted),
        ...saved,
      ],
      wanted,
      filter,
    );
  };
  return {
    ...search,
    entries: listOf({ hits, proposals }),
    /** Pierwszy wynik po odpowiedzi serwera, a bez niej to, co wiemy sami. */
    askFirst: async () => listOf(await ask())[0],
    remember,
    dialog,
  };
}
