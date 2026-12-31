const dates = { until: "Do kiedy", submit: "Dodaj" };

export const texts = {
  loading: "Wczytuję zadania",
  notAll: "Pokazuję pierwsze 200. Najpierw te, które są do zrobienia.",
  screen: {
    title: "Zadania",
    lead: "Co masz do zrobienia i co obiecaliśmy klientom.",
    today: "Na dziś",
    later: "Później",
    broken: "Niedotrzymane obietnice",
    new: "Nowe zadanie",
    newText: "Zadanie dla kogoś innego trafi na listę tej osoby, nie na Twoją.",
    hidden: "Nie widzisz tego klienta",
  },
  proposed: {
    check: "Sprawdź, zanim dodasz: czegoś w tym zdaniu brakuje albo coś nie jest pewne.",
    unknown:
      "Nie wiadomo, czy zadanie się zapisało, bo zabrakło odpowiedzi. Dodaj jeszcze raz: to samo zadanie nie powstanie dwa razy.",
    customerHint: "Nie musisz go podawać.",
    noCustomer: "Bez klienta",
  },
  tasks: {
    title: "Zadania",
    none: "Nic nie czeka na zrobienie.",
    finish: "Zrobione",
    finished: "zrobione",
    add: {
      ...dates,
      open: "Dodaj zadanie",
      what: "Co zrobić",
      who: "Kto",
      done: "Zadanie dodane",
    },
    change: {
      open: "Popraw",
      title: "Popraw zadanie",
      submit: "Zapisz",
      done: "Zadanie zapisane",
    },
  },
  promises: {
    title: "Obietnice",
    none: "Nic klientowi nie obiecaliśmy.",
    keep: "Dotrzymane",
    kept: "dotrzymane",
    keptLate: "po terminie, ale zrobione",
    add: {
      ...dates,
      open: "Dodaj obietnicę",
      text: "Nowy termin to nowa obietnica. Starej się nie przesuwa.",
      what: "Co obiecaliśmy",
      who: "Kto obiecał",
      done: "Obietnica zapisana",
    },
  },
  comments: {
    title: "Komentarze",
    loading: "Wczytuję komentarze",
    none: "Nikt jeszcze nic nie napisał.",
    more: "Pokaż starsze",
    open: "Dodaj komentarz",
    label: "Komentarz",
    notify: "Powiadom",
    submit: "Dodaj",
    done: "Komentarz dodany",
  },
} as const;
