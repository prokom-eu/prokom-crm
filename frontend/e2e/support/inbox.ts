import type { Page } from "@playwright/test";

const message = (id: number, text: string, more: object = {}) => ({
  id: `00000000-0000-4000-8000-00000000000${String(id)}`,
  text,
  subject: null,
  occurred_at: new Date(Date.now() - id * 3_600_000).toISOString(),
  read_at: null,
  ...more,
});

/** Skrzynka z wiadomościami, bez czekania na zdarzenia. */
export async function withMessages(page: Page) {
  const items = [
    message(1, "W sprawie BIZ/2027/01/003 minął termin odpowiedzi.", {
      subject: { kind: "case", id: "00000000-0000-4000-8000-0000000000aa" },
    }),
    message(2, "Anna Testowa pisze do Ciebie w sprawie BIZ/2027/01/002."),
    message(3, "Nowy klucz dostępu na Twoim koncie.", { read_at: new Date().toISOString() }),
  ];
  await page.route("**/api/v1/notifications", (route) =>
    route.fulfill({ json: { unread: 12, items } }),
  );
}
