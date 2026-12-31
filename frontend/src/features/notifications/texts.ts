export const texts = {
  title: "Powiadomienia",
  button: (unread: number, isFailed: boolean) => {
    if (isFailed) return "Powiadomienia, nie udało się wczytać";
    return unread ? `Powiadomienia, nowe: ${String(unread)}` : "Powiadomienia";
  },
  loading: "Wczytuję powiadomienia",
  retry: "Wczytaj ponownie",
  fresh: "Nowe",
  readAt: (when: string) => `przeczytane ${when}`,
  markRead: "Oznacz jako przeczytane",
  marked: "Oznaczone jako przeczytane",
  empty: {
    title: "Nic nowego",
    text: "Tu przyjdzie wiadomość, gdy ktoś napisze do Ciebie albo coś będzie wymagać uwagi.",
  },
} as const;
