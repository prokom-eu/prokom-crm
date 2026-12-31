import type { ApiProblem } from "@/shared/api/problem";

import { isLoggedOut, isRefusal, isSent, nextStep, refusing, type Step } from "./step";
import { type Attachment, type Store, type Waiting, withoutRefusals } from "./waiting";

export interface Asking {
  /** Wysyłanie w tle nie jest pracą, więc nie przedłuża sesji porzuconego komputera. */
  isInBackground: boolean;
}

export interface Server {
  /** Kto jest teraz zalogowany w tej przeglądarce. */
  whoAmI: (asking: Asking) => Promise<string>;
  /** Oddaje identyfikator szkicu. */
  saveNote: (one: Waiting, asking: Asking) => Promise<string>;
  savePhoto: (draftId: string, photo: Attachment, asking: Asking) => Promise<void>;
}

export interface State {
  waiting: Waiting[];
  /** Te, które już raz nie doszły. O zwykłym wysyłaniu nikt nie musi wiedzieć. */
  late: ReadonlySet<string>;
  /** Bez ponownego logowania nic nie wyjdzie. */
  needsLogin: boolean;
  /** Czy zapis przetrwa zamknięcie przeglądarki. */
  lasts: boolean;
}

interface Parts {
  store: Store;
  server: Server;
  /** Odmowa słowami dla człowieka. */
  explain: (refusal: ApiProblem) => string;
  /** Na serwerze jest coś nowego. */
  onSent: (asking: Asking) => void;
}

/** Wysyła zapisy po kolei. Zapis znika stąd dopiero, gdy serwer potwierdzi całość. */
export function createQueue({ store, server, explain, onSent }: Parts) {
  let state: State = { waiting: [], late: new Set(), needsLogin: false, lasts: true };
  let shownTo: string | undefined;
  let running: Promise<void> | undefined;
  let following: Promise<void> | undefined;
  const listeners = new Set<() => void>();

  const show = (change: Partial<State>) => {
    state = { ...state, ...change };
    listeners.forEach((listener) => {
      listener();
    });
  };
  const read = async () => {
    const [all, lasts] = [await store.all(), await store.lasts()];
    show({ waiting: all.filter(({ personId }) => personId === shownTo), lasts });
    return state.waiting;
  };
  const markLate = (...keys: string[]) => {
    show({ late: new Set([...state.late, ...keys]) });
  };

  /** Także te, przy których telefon zamknął kartę tuż po potwierdzeniu serwera. */
  const forgetSent = async () => {
    const sent = (await store.all()).filter(isSent);
    for (const { key } of sent) await store.remove(key);
  };

  const take = async ({ one, photo }: Step, asking: Asking) => {
    const { key } = one;
    if (photo) {
      await server.savePhoto(one.draftId ?? "", photo, asking);
      await store.change(key, (kept) => ({
        ...kept,
        photos: kept.photos.filter((other) => other.key !== photo.key),
      }));
    } else {
      const draftId = await server.saveNote(one, asking);
      await store.change(key, (kept) => ({ ...kept, draftId }));
    }
    await forgetSent();
    onSent(asking);
  };

  const isStill = async (personId: string, asking: Asking) => {
    const isSame = (await server.whoAmI(asking)) === personId;
    show({ needsLogin: !isSame });
    return isSame;
  };

  const sendAll = async (personId: string, first: Asking) => {
    shownTo = personId;
    await forgetSent();
    let asking = first;
    const tried = new Set<string>();
    let step = nextStep(await read(), tried);
    for (; step; step = nextStep(await read(), tried)) {
      tried.add(step.photo?.key ?? step.one.key);
      // why: zdjęcia idą minutami, a w tym czasie w drugiej karcie mógł się zalogować ktoś inny.
      // Gdy samo to pytanie pada, sieci nie ma i nie warto próbować dalej.
      if (!(await isStill(personId, asking))) return;
      try {
        await take(step, asking);
      } catch (error) {
        if (isLoggedOut(error)) throw error;
        // why: odmowa mogła dotyczyć kogoś, kto zalogował się w trakcie wysyłania.
        if (isRefusal(error) && !(await isStill(personId, asking))) return;
        if (isRefusal(error)) await store.change(step.one.key, refusing(step, explain(error)));
        // Kłopot z jednym zapisem nie zatrzymuje następnych.
        else markLate(step.one.key);
      }
      // Pracą jest samo kliknięcie, a nie minuty wysyłania zdjęć po nim.
      asking = { isInBackground: true };
    }
  };

  const run = async (personId: string, asking: Asking) => {
    try {
      await sendAll(personId, asking);
    } catch (error) {
      // Zapisy zostają w przeglądarce. Następna próba przyjdzie sama.
      if (isLoggedOut(error)) show({ needsLogin: true });
    }
    await read().catch(() => undefined);
    markLate(...state.waiting.map(({ key }) => key));
  };

  /** Najwyżej jedna próba trwa i jedna czeka, żeby po długiej przerwie nie poszło ich dziesięć. */
  const send = (personId: string, asking: Asking = { isInBackground: true }): Promise<void> => {
    if (!running) {
      running = run(personId, asking).finally(() => {
        running = undefined;
      });
      return running;
    }
    following ??= running.then(() => {
      following = undefined;
      return send(personId, asking);
    });
    return following;
  };

  return {
    current: () => state,
    subscribe: (listener: () => void) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    /** Pada tylko wtedy, gdy zapisu naprawdę nie ma. */
    add: async (one: Waiting) => {
      shownTo ??= one.personId;
      await store.add(one);
      // why: błąd samego odczytu kazałby zapisać to samo drugi raz, z nowym kluczem.
      await read().catch(() => {
        show({ waiting: [...state.waiting, one] });
      });
    },
    send,
    /** Ktoś chce spróbować jeszcze raz mimo odmowy. */
    retry: async (key: string) => {
      await store.change(key, withoutRefusals);
      await read();
    },
    remove: async (key: string) => {
      await store.remove(key);
      await read();
    },
  };
}

export type Queue = ReturnType<typeof createQueue>;
