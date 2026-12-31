import type { DayItem } from "./api";

type Kind = DayItem["kind"];
type Situation = Exclude<DayItem["situation"], "LATE" | "DRAFT">;

const COUNTS = [
  "",
  "Jedna",
  "Dwie",
  "Trzy",
  "Cztery",
  "Pięć",
  "Sześć",
  "Siedem",
  "Osiem",
  "Dziewięć",
  "Dziesięć",
];
/** Polska odmiana: 1 sprawa, 3 sprawy, 5 spraw, 12 spraw, 22 sprawy. */
function forms(count: number, [one, few, many]: [string, string, string]) {
  if (count === 1) return one;
  const isFew = [2, 3, 4].includes(count % 10) && ![12, 13, 14].includes(count % 100);
  return isFew ? few : many;
}
const thanks = (me: string) => `Pozdrawiamy\n${me}, PRO-KOM`;

export const texts = {
  title: (count: number) =>
    `${COUNTS[count] ?? String(count)} ${forms(count, ["sprawa", "sprawy", "spraw"])} do końca dnia`,
  loading: "Układam dzień",
  lead: "Im wyżej, tym pilniej.",
  clear: "Dziś",
  queue: "Kolejka",
  notAll: "Pokazuję najpilniejsze. Reszta jest na listach spraw, zadań i szkiców.",
  whose: { label: "Czyj dzień", MINE: "Mój", COMPANY: "Cała firma", other: "Wybrana osoba" },
  reaction: {
    title: "Wymaga reakcji",
    none: "Nikt nie czeka za długo",
    answers: (count: number) =>
      `${String(count)} ${forms(count, ["klient czeka", "klienci czekają", "klientów czeka"])} na odpowiedź po terminie`,
    promises: (count: number) =>
      `${String(count)} ${forms(count, ["obietnica", "obietnice", "obietnic"])} po terminie`,
    drafts: (count: number) =>
      `${String(count)} ${forms(count, ["szkic", "szkice", "szkiców"])}: klient czeka dziś`,
  },
  allDone: {
    title: "Wszystko załatwione",
    text: "Nic już dziś na Ciebie nie czeka.",
    textOther: "Nic już dziś nie czeka.",
    tomorrow: "Niżej jest to, co czeka na następny dzień pracy.",
  },
  late: {
    answer: "Klient czeka za długo",
    CASE: "Następny krok po terminie",
    TASK: "Zadanie po terminie",
    PROMISE: "Obietnica po terminie",
    DRAFT: "Klient czeka dziś",
  } satisfies Record<Kind | "answer", string>,
  situations: {
    FAULT: "Awaria czeka na odpowiedź",
    SOON: "Mało czasu",
    ANSWER: "Czeka na odpowiedź",
    TODAY: "Na dziś",
    TOMORROW: "Następny dzień pracy",
  } satisfies Record<Situation, string>,
  written: (when: string) => `zapisane ${when}`,
  days: (count: number) => `${String(count)} ${count === 1 ? "dzień" : "dni"}`,
  daysLeft: (count: number) =>
    `${forms(count, ["został", "zostały", "zostało"])} ${String(count)} ${count === 1 ? "dzień" : "dni"}`,
  left: (time: string) => `zostało ${time}`,
  over: (time: string) => `${time} po terminie`,
  step: (step: string) => `Następny krok: ${step}`,
  hidden: "Nie widzisz tego klienta",
  nobody: "Jeszcze niczyja",
  forward: (stage: string) => `Dalej: ${stage}`,
  changeStep: "Zmień następny krok",
  finishDraft: "Dokończ",
  call: (phone: string) => `Zadzwoń ${phone}`,
  openCase: "Otwórz sprawę",
  message: {
    label: "Wiadomość do klienta",
    hint: "Popraw po swojemu. Panel niczego nie wysyła, tylko kopiuje.",
    show: "Gotowa wiadomość",
    copy: "Kopiuj",
    copied: "Skopiowane. Wklej do maila albo SMS-a.",
    failed: "Nie udało się skopiować. Zaznacz tekst i skopiuj ręcznie.",
    late: (me: string) =>
      `Dzień dobry,\nprzepraszamy, że czekają Państwo na odpowiedź dłużej, niż powinni. Zajmujemy się tą sprawą. Kiedy możemy zadzwonić?\n${thanks(me)}`,
    waiting: (until: string, me: string) =>
      `Dzień dobry,\ndziękujemy za wiadomość. Zajmujemy się tą sprawą i odpowiemy najpóźniej ${until}.\n${thanks(me)}`,
    promise: (me: string) =>
      `Dzień dobry,\nnie dotrzymaliśmy terminu, na który się umówiliśmy, i przepraszamy. Kiedy możemy zadzwonić, żeby ustalić nowy?\n${thanks(me)}`,
  },
  done: "Zrobione dziś",
  leftAlone: {
    title: "Sprawy bez czynnego opiekuna",
    text: "Opiekun odszedł albo nie ma już tej linii. Otwórz sprawę i przekaż ją komuś.",
    owner: (name: string) => `Opiekun: ${name}`,
  },
} as const;
