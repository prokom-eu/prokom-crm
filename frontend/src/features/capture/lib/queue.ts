import { ApiProblem } from "@/shared/api/problem";

import type { Attachment, Store, Waiting } from "./waiting";

export interface Server {
  /** Kto jest teraz zalogowany w tej przeglądarce. */
  whoAmI: () => Promise<string>;
  /** Oddaje identyfikator szkicu. */
  saveNote: (one: Waiting) => Promise<string>;
  savePhoto: (draftId: string, photo: Attachment) => Promise<void>;
}

export interface State {
  waiting: Waiting[];
  isSending: boolean;
}

interface Parts {
  store: Store;
  server: Server;
  /** Odmowa słowami dla człowieka. */
  explain: (refusal: ApiProblem) => string;
  /** Na serwerze jest coś nowego. */
  onSent: () => void;
}

const MAY_PASS = [401, 408, 429];

/** Odmowa nie zmieni się od powtarzania. Brak sieci, awaria i koniec sesji mogą. */
const isRefusal = (error: unknown): error is ApiProblem =>
  error instanceof ApiProblem && error.status < 500 && !MAY_PASS.includes(error.status);

/** Wysyła zapisy po kolei. Zapis znika stąd dopiero, gdy serwer potwierdzi całość. */
export function createQueue({ store, server, explain, onSent }: Parts) {
  let state: State = { waiting: [], isSending: false };
  let shownTo: string | undefined;
  let last = Promise.resolve();
  const listeners = new Set<() => void>();

  const show = (change: Partial<State>) => {
    state = { ...state, ...change };
    listeners.forEach((listener) => {
      listener();
    });
  };
  const read = async () => {
    const all = await store.all();
    show({ waiting: all.filter(({ personId }) => personId === shownTo) });
    return state.waiting;
  };

  const sendOne = async ({ key, photos, ...one }: Waiting) => {
    const draftId = one.draftId ?? (await server.saveNote({ key, photos, ...one }));
    await store.change(key, (kept) => ({ ...kept, draftId }));
    for (const photo of photos) {
      await server.savePhoto(draftId, photo);
      await store.change(key, (kept) => ({
        ...kept,
        photos: kept.photos.filter((other) => other.key !== photo.key),
      }));
    }
    await store.remove(key);
    onSent();
  };

  const sendAll = async (personId: string) => {
    shownTo = personId;
    const tried = new Set<string>();
    const nextOf = (waiting: Waiting[]) =>
      waiting.find(({ key, refusal }) => !refusal && !tried.has(key));
    let next = nextOf(await read());
    if (!next) return;
    show({ isSending: true });
    // why: w drugiej karcie mógł się zalogować ktoś inny, a szkic trafiłby na jego nazwisko.
    if ((await server.whoAmI()) !== personId) return;
    for (; next; next = nextOf(await read())) {
      const { key } = next;
      tried.add(key);
      try {
        await sendOne(next);
      } catch (error) {
        if (!isRefusal(error)) throw error;
        const refusal = explain(error);
        await store.change(key, (kept) => ({ ...kept, refusal }));
      }
    }
  };

  const send = (personId: string) => {
    last = last
      .then(() => sendAll(personId))
      // Zapisy zostają w przeglądarce. Następna próba przyjdzie sama.
      .catch(() => undefined)
      .then(async () => {
        await read().catch(() => undefined);
        if (state.isSending) show({ isSending: false });
      });
    return last;
  };

  return {
    /** Czy zapis przetrwa zamknięcie przeglądarki. */
    lasts: store.lasts,
    current: () => state,
    subscribe: (listener: () => void) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    add: async (one: Waiting) => {
      shownTo ??= one.personId;
      await store.add(one);
      await read();
    },
    send,
    /** Ktoś chce spróbować jeszcze raz mimo odmowy. */
    retry: async (key: string) => {
      await store.change(key, (kept) => {
        const again = { ...kept };
        delete again.refusal;
        return again;
      });
      await read();
    },
    remove: async (key: string) => {
      await store.remove(key);
      await read();
    },
  };
}

export type Queue = ReturnType<typeof createQueue>;
