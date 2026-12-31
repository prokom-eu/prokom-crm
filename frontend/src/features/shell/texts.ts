import { COMPANY_PHONE } from "@/shared/company";

export const texts = {
  skip: "Przejdź do treści",
  menu: {
    title: "Menu",
    toggle: "Zwiń albo rozwiń menu",
    expand: "Rozwiń menu",
    toggleKeys: "Ctrl B",
    width: "Szerokość menu",
    widthHint: "Przeciągnij albo użyj strzałek. Dwa kliknięcia przywracają zwykłą szerokość.",
    loading: "Wczytuję menu",
    failed: "Lista Twoich ekranów się nie wczytała.",
    retry: "Wczytaj ponownie",
    empty: "Nie masz jeszcze włączonych modułów. Pojawią się tu same, gdy właściciel je włączy.",
  },
  phone: { title: "Skróty", start: "Start", more: "Więcej" },
  shortcuts: "Najczęstsze ekrany",
  account: "Moje konto",
  appearance: "Wygląd",
  feedback: "Uwaga",
  sendFeedback: "Wyślij uwagę",
  offline:
    "Nie ma internetu. Możesz czytać to, co jest na ekranie. Zapisywanie wróci razem z siecią.",
  offlineWithCapture:
    "Nie ma internetu. Możesz czytać to, co jest na ekranie, a Szybki zapis działa: wyśle się sam. Inne zmiany wrócą razem z siecią.",
  start: {
    title: (firstName: string | undefined) => (firstName ? `Dzień dobry, ${firstName}` : "Start"),
    lead: "Wszystko, co możesz dziś otworzyć.",
    emptyTitle: "Twoje miejsce jest gotowe",
    emptyText:
      "Klienci, sprawy i oferty pojawią się tu, gdy właściciel włączy pierwszy moduł. Na razie ustaw wygląd po swojemu.",
  },
  more: { title: "Więcej", lead: "Wszystko, co należy do Twojego stanowiska." },
  install: {
    title: "Panel na ekranie telefonu",
    text: "Otwiera się jak aplikacja, bez paska przeglądarki.",
    iphone: {
      title: "iPhone (Safari)",
      how: "Udostępnij, a potem „Do ekranu początkowego”. Aplikacja poprosi o osobne logowanie i nie zobaczy zapisów, które czekają w Safari, więc najpierw poczekaj, aż się wyślą.",
    },
    android: {
      title: "Android (Chrome)",
      how: "Menu z trzema kropkami, a potem „Dodaj do ekranu głównego”.",
    },
  },
  missing: {
    title: "Nie ma tu takiego ekranu",
    text: "Adres jest nieaktualny albo nie masz dostępu. Jeśli potrzebujesz tego ekranu do pracy, zapytaj właściciela.",
    back: "Wróć na start",
  },
  broken: {
    title: "Ten ekran się nie otworzył",
    text: `Spróbuj jeszcze raz. Jeśli to nie pomoże, zgłoś to przyciskiem „Uwaga” albo zadzwoń: ${COMPANY_PHONE}.`,
    retry: "Spróbuj ponownie",
  },
} as const;
