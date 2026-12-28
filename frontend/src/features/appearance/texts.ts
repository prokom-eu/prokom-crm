export const texts = {
  title: "Wygląd",
  lead: "Zmiany widać od razu i idą za Tobą na każde urządzenie.",
  palettes: "Gotowe zestawy",
  palette: {
    forest: "Las",
    ocean: "Ocean",
    dusk: "Zmierzch",
    amber: "Bursztyn",
    graphite: "Grafit",
    north: "Północ",
  },
  theme: "Tryb",
  themes: { light: "Jasny", dark: "Ciemny", system: "Jak w systemie" },
  textSize: "Wielkość tekstu",
  textSizes: { normal: "Zwykła", larger: "Większa", largest: "Największa" },
  reset: "Przywróć domyślny",
  notSaved: {
    offline: "Nie udało się zapisać wyglądu. Sprawdź internet i wybierz jeszcze raz.",
    loggedOut:
      "Nie udało się zapisać wyglądu, bo sesja wygasła. Zaloguj się i wybierz jeszcze raz.",
    refused: "Nie udało się zapisać wyglądu. Spróbuj za chwilę.",
  },
} as const;
