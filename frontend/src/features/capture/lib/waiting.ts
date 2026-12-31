/** Co ktoś zapisał w kilka sekund. Nic nie jest wymagane. */
export interface Note {
  text: string;
  phone: string;
  waits_today: boolean;
  /** Chwila napisania, a nie wysłania: od niej liczy się czas odpowiedzi. */
  captured_at: string;
}

export interface Attachment {
  key: string;
  name: string;
  content: Blob;
  /** Tego pliku serwer nie przyjął. Pozostałe idą dalej. */
  refusal?: string;
}

/** Zapis, który leży w przeglądarce, dopóki serwer nie potwierdzi całości. */
export interface Waiting {
  /** Klucz idempotencji: ten sam zapis wysłany drugi raz daje ten sam szkic. */
  key: string;
  /** Panel nie pokaże ani nie wyśle cudzego zapisu. To nie szyfr: chroni blokada komputera. */
  personId: string;
  note: Note;
  /** Zdjęcia, których serwer jeszcze nie ma. */
  photos: Attachment[];
  /** Szkic jest już na serwerze, brakuje tylko zdjęć. */
  draftId?: string;
  /** Serwer odmówił. Ponawianie nic nie da, dopóki ktoś nie zdecyduje. */
  refusal?: string;
}

export interface Store {
  /** Czy zapis przetrwa zamknięcie przeglądarki. */
  lasts: () => Promise<boolean>;
  /** Od najstarszych. */
  all: () => Promise<Waiting[]>;
  add: (one: Waiting) => Promise<void>;
  /** Nic nie robi, gdy zapisu już nie ma: mogła go wysłać druga karta. */
  change: (key: string, change: (one: Waiting) => Waiting) => Promise<void>;
  remove: (key: string) => Promise<void>;
}

/** Dlaczego zapis stoi i czeka na decyzję człowieka. */
export const refusalOf = ({ refusal, photos }: Waiting) =>
  refusal ?? photos.find((photo) => photo.refusal)?.refusal;

/** Ktoś chce spróbować jeszcze raz. */
export const withoutRefusals = (one: Waiting): Waiting =>
  withoutRefusal({ ...one, photos: one.photos.map(withoutRefusal) });

function withoutRefusal<One extends { refusal?: string }>(one: One): One {
  const again = { ...one };
  delete again.refusal;
  return again;
}

export const byAge = (one: Waiting, other: Waiting) =>
  one.note.captured_at.localeCompare(other.note.captured_at);

/** Gdy przeglądarka nie daje miejsca, np. w oknie prywatnym. Znika razem z kartą. */
export function memoryStore(): Store {
  const kept = new Map<string, Waiting>();
  return {
    lasts: () => Promise.resolve(false),
    all: () => Promise.resolve([...kept.values()].sort(byAge)),
    add: (one) => {
      kept.set(one.key, one);
      return Promise.resolve();
    },
    change: (key, change) => {
      const one = kept.get(key);
      if (one) kept.set(key, change(one));
      return Promise.resolve();
    },
    remove: (key) => {
      kept.delete(key);
      return Promise.resolve();
    },
  };
}
