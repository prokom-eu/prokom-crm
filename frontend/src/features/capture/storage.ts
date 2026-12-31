import { byAge, memoryStore, type Store, type Waiting } from "./lib/waiting";

const NAME = "szybki-zapis";
const NOTES = "notes";

/**
 * Zapisy w IndexedDB: przetrwają zamknięcie karty i wyłączenie telefonu. Sprawdza je
 * `e2e/capture.spec.ts` w prawdziwej przeglądarce.
 */
export function deviceStore(): Store {
  let opening: Promise<Store> | undefined;
  const forget = () => {
    opening = undefined;
  };
  // why: dopiero przy pierwszym użyciu, bo serwer strony nie ma bazy przeglądarki.
  const store = () => (opening ??= openStore(forget));
  const ask = async <Result>(act: (store: Store) => Promise<Result>) => {
    try {
      return await act(await store());
    } catch (error) {
      // why: telefon potrafi zamknąć bazę karcie, która była w tle. Drugie otwarcie wystarcza.
      if (!(error instanceof DOMException && error.name === "InvalidStateError")) throw error;
      forget();
      return act(await store());
    }
  };
  return {
    lasts: () => ask((one) => one.lasts()),
    all: () => ask((one) => one.all()),
    add: (waiting) => ask((one) => one.add(waiting)),
    change: (key, change) => ask((one) => one.change(key, change)),
    remove: (key) => ask((one) => one.remove(key)),
  };
}

async function openStore(onClosed: () => void): Promise<Store> {
  try {
    return lastingStore(await openDatabase(), onClosed);
  } catch {
    return memoryStore();
  }
}

function openDatabase(): Promise<IDBDatabase> {
  const opening = indexedDB.open(NAME, 1);
  opening.onupgradeneeded = () => {
    opening.result.createObjectStore(NOTES, { keyPath: "key" });
  };
  return answer(opening);
}

function lastingStore(database: IDBDatabase, onClosed: () => void): Store {
  let hasAsked = false;
  database.onclose = onClosed;
  // why: nowa wersja panelu w drugiej karcie nie może czekać, aż ktoś zamknie tę.
  database.onversionchange = () => {
    database.close();
    onClosed();
  };
  const write = async (act: (notes: IDBObjectStore) => void) => {
    const transaction = database.transaction(NOTES, "readwrite", { durability: "strict" });
    act(transaction.objectStore(NOTES));
    await committed(transaction);
  };
  return {
    lasts: () => Promise.resolve(true),
    all: async () => {
      const notes = database.transaction(NOTES).objectStore(NOTES);
      return (await answer(notes.getAll() as IDBRequest<Waiting[]>)).sort(byAge);
    },
    add: async (one) => {
      await write((notes) => notes.put(one));
      // Bez tej zgody przeglądarka może posprzątać dane, gdy brakuje miejsca.
      // why: nie czekamy, bo przeglądarka może najpierw zapytać człowieka.
      if (!hasAsked) void navigator.storage.persist().catch(() => false);
      hasAsked = true;
    },
    change: (key, change) =>
      write((notes) => {
        const asked = notes.get(key) as IDBRequest<Waiting | undefined>;
        asked.onsuccess = () => {
          if (asked.result) notes.put(change(asked.result));
        };
      }),
    remove: (key) => write((notes) => notes.delete(key)),
  };
}

const answer = <Result>(request: IDBRequest<Result>) =>
  new Promise<Result>((resolve, reject) => {
    request.onsuccess = () => {
      resolve(request.result);
    };
    request.onerror = () => {
      reject(request.error ?? new Error("IndexedDB refused"));
    };
  });

const committed = (transaction: IDBTransaction) =>
  new Promise<void>((resolve, reject) => {
    transaction.oncomplete = () => {
      resolve();
    };
    // why: przy braku miejsca zapis pada dopiero na końcu, a osoba musi o tym wiedzieć.
    transaction.onabort = () => {
      reject(transaction.error ?? new Error("IndexedDB refused"));
    };
  });
