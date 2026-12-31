import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { openShell } from "@/features/shell/__tests__/openShell";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));

const INBOX = "GET notifications";
const READ = "POST notifications/read";
const message = (id: string, more: object = {}) => ({
  id,
  text: `Wiadomość ${id}`,
  subject: null,
  occurred_at: "2027-01-08T09:00:00Z",
  read_at: null,
  ...more,
});
const ABOUT_CASE = message("m1", { subject: { kind: "case", id: "s1" } });
const ACCESS = message("m2", { subject: { kind: "staff_user", id: "o1" } });
const OLD = message("m3", { read_at: "2027-01-08T10:00:00Z" });
const inbox = (unread: number, ...items: object[]) => ({ unread, items });

/** Skrzynka, która po oznaczeniu oddaje następne wiadomości, tak jak serwer. */
function changing(before: object, after: { unread: number; items: object[] }) {
  let current = before;
  return {
    [INBOX]: () => Response.json(current),
    [READ]: () => {
      current = after;
      return Response.json({ unread: after.unread });
    },
  };
}

async function openWindow(name: RegExp | string) {
  fireEvent.click(await screen.findByRole("button", { name }));
  return within(await screen.findByRole("dialog", { name: "Powiadomienia" }));
}

describe("powiadomienia", () => {
  it("licznik mówi, ile jest nowych, a lista prowadzi do sprawy", async () => {
    openShell({ [INBOX]: inbox(2, ABOUT_CASE, ACCESS, OLD) });

    const list = await openWindow("Powiadomienia, nowe: 2");

    expect(list.getAllByRole("listitem")).toHaveLength(3);
    expect(list.getAllByText("Nowe")).toHaveLength(2);
    expect(list.getByRole("link", { name: /Wiadomość m1/ })).toHaveAttribute("href", "/sprawy/s1");
    // Zmiana dostępu nie ma swojego ekranu, więc nie udaje linku.
    expect(list.queryByRole("link", { name: /Wiadomość m2/ })).toBeNull();
  });

  it("samo otwarcie okna niczego nie oznacza, dopiero przycisk", async () => {
    const api = openShell(changing(inbox(60, ABOUT_CASE, ACCESS, OLD), inbox(58, message("m4"))));
    const list = await openWindow(/nowe: 60/);
    expect(api.bodies(READ)).toEqual([]);

    fireEvent.click(list.getByRole("button", { name: "Oznacz jako przeczytane" }));

    // Po widocznych przychodzą następne, więc zalew nie ukryje ostrzeżenia (docs/05 §9).
    expect(await list.findByText("Wiadomość m4")).toBeVisible();
    expect(api.bodies(READ)).toEqual([{ ids: ["m1", "m2"] }]);
  });

  it("wejście w wiadomość oznacza tylko ją i zamyka okno", async () => {
    const api = openShell(changing(inbox(2, ABOUT_CASE, ACCESS), inbox(1, ACCESS)));
    const list = await openWindow(/nowe: 2/);

    fireEvent.click(list.getByRole("link", { name: /Wiadomość m1/ }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).toBeNull();
    });
    expect(api.bodies(READ)).toEqual([{ ids: ["m1"] }]);
    expect(await screen.findByRole("button", { name: "Powiadomienia, nowe: 1" })).toBeVisible();
  });

  it("pusta skrzynka mówi, co tu będzie", async () => {
    openShell({ [INBOX]: inbox(0) });

    const list = await openWindow("Powiadomienia");

    expect(list.getByText("Nic nowego")).toBeVisible();
    expect(list.queryByRole("button", { name: "Oznacz jako przeczytane" })).toBeNull();
  });

  it("awaria nie udaje pustej skrzynki", async () => {
    openShell({ [INBOX]: [refuse(400, "error"), refuse(400, "error"), inbox(1, ACCESS)] });

    const list = await openWindow("Powiadomienia");
    fireEvent.click(await list.findByRole("button", { name: "Wczytaj ponownie" }));

    expect(await list.findByText("Wiadomość m2")).toBeVisible();
  });
});
