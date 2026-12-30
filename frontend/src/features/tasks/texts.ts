const dates = { until: "Do kiedy", submit: "Dodaj" };

export const texts = {
  loading: "Wczytuję zadania",
  notAll: "Pokazuję pierwsze 200. Najpierw te, które są do zrobienia.",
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
      choose: "Wybierz osobę.",
      done: "Zadanie dodane",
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
