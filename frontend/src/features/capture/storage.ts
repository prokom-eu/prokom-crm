import { byAge, memoryStore, type Store, type Waiting } from "./lib/waiting";

const NAME = "szybki-zapis";
const NOTES = "notes";

/**
 * Zapisy w IndexedDB: przetrwają zamknięcie karty i wyłączenie telefonu. Sprawdza je
 * `e2e/capture.spec.ts` w prawdziwej przeglądarce.
 */
export function deviceStore(): Store {
  let opening: Promise<Store> | undefined;
  // why: dopiero przy pierwszym użyciu, bo serwer strony nie ma bazy przeglądarki.
  const store = () => (opening ??= openStore());
  return {
    lasts: async () => (await store()).lasts(),
    all: async () => (await store()).all(),
    add: async (one) => (await store()).add(one),
    change: async (key, change) => (await store()).change(key, change),
    remove: async (key) => (await store()).remove(key),
  };
}

async function openStore(): Promise<Store> {
  try {
    return lastingStore(await openDatabase());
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

function lastingStore(database: IDBDatabase): Store {
  // why: nowa wersja panelu w drugiej karcie nie może czekać, aż ktoś zamknie tę.
  database.onversionchange = () => {
    database.close();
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
      await navigator.storage.persist().catch(() => false);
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
