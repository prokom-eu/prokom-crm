export const texts = {
  title: "Powiadomienia",
  button: (unread: number) => (unread ? `Powiadomienia, nowe: ${String(unread)}` : "Powiadomienia"),
  loading: "Wczytuję powiadomienia",
  retry: "Wczytaj ponownie",
  fresh: "Nowe",
  markRead: "Oznacz jako przeczytane",
  empty: {
    title: "Nic nowego",
    text: "Tu przyjdzie wiadomość, gdy ktoś napisze do Ciebie albo coś będzie wymagać uwagi.",
  },
} as const;
