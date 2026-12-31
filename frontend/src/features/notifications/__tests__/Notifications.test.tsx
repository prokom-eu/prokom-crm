import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { ME, openShell } from "@/features/shell/__tests__/openShell";
import { leaveTo } from "@/shared/navigation";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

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

/** Przycisk czeka, aż lista się odświeży i chwilę postoi. */
async function ready(list: Awaited<ReturnType<typeof openWindow>>) {
  await waitFor(
    () => {
      const mark = list.getByRole("button", { name: "Oznacz jako przeczytane" });
      expect(mark).not.toHaveAttribute("aria-busy");
    },
    { timeout: 3000 },
  );
}

async function openWindow(name: RegExp | string) {
  fireEvent.click(await screen.findByRole("button", { name }));
  return within(await screen.findByRole("dialog", { name: "Powiadomienia" }));
}

describe("powiadomienia", () => {
  it("licznik mówi, ile jest nowych, a lista prowadzi do sprawy", async () => {
    openShell({ [INBOX]: inbox(2, ABOUT_CASE, ACCESS, OLD) });

    const list = await openWindow("Powiadomienia, nowe: 2");

    expect(await list.findAllByRole("listitem")).toHaveLength(3);
    expect(list.getAllByText("Nowe")).toHaveLength(2);
    expect(list.getByRole("link", { name: /Wiadomość m1/ })).toHaveAttribute("href", "/sprawy/s1");
    // Kto widzi godzinę, której nie pamięta, wie, że czytał ktoś inny (docs/16, S38).
    expect(list.getByText(/przeczytane .*11:00/)).toBeVisible();
    // Zmiana dostępu nie ma swojego ekranu, więc nie udaje linku.
    expect(list.queryByRole("link", { name: /Wiadomość m2/ })).toBeNull();
  });

  it("samo otwarcie okna niczego nie oznacza, dopiero przycisk", async () => {
    const api = openShell(changing(inbox(60, ABOUT_CASE, ACCESS, OLD), inbox(58, message("m4"))));
    const list = await openWindow(/nowe: 60/);
    expect(api.bodies(READ)).toEqual([]);

    await ready(list);
    fireEvent.click(list.getByRole("button", { name: "Oznacz jako przeczytane" }));

    // Po widocznych przychodzą następne, więc zalew nie ukryje ostrzeżenia (docs/05 §9).
    expect(await list.findByText("Wiadomość m4")).toBeVisible();
    // Drugie kliknięcie trafia już w następne, których nikt nie zdążył zobaczyć.
    fireEvent.click(list.getByRole("button", { name: "Oznacz jako przeczytane" }));
    expect(api.bodies(READ)).toEqual([{ ids: ["m1", "m2"] }]);
  });

  it("wejście w wiadomość oznacza tylko ją i zamyka okno", async () => {
    const api = openShell(changing(inbox(2, ABOUT_CASE, ACCESS), inbox(1, ACCESS)));
    const list = await openWindow(/nowe: 2/);

    fireEvent.click(await list.findByRole("link", { name: /Wiadomość m1/ }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).toBeNull();
    });
    expect(api.bodies(READ)).toEqual([{ ids: ["m1"] }]);
    expect(await screen.findByRole("button", { name: "Powiadomienia, nowe: 1" })).toBeVisible();
  });

  it("pusta skrzynka mówi, co tu będzie", async () => {
    openShell({ [INBOX]: inbox(0) });

    const list = await openWindow("Powiadomienia");

    expect(await list.findByText("Nic nowego")).toBeVisible();
    expect(list.queryByRole("button", { name: "Oznacz jako przeczytane" })).toBeNull();
  });

  it("awaria nie udaje pustej skrzynki", async () => {
    openShell({ [INBOX]: [refuse(400, "error"), refuse(400, "error"), inbox(1, ACCESS)] });

    const list = await openWindow("Powiadomienia, nie udało się wczytać");
    expect(await list.findByRole("alert")).toBeVisible();
    fireEvent.click(await list.findByRole("button", { name: "Wczytaj ponownie" }));

    expect(await list.findByText("Wiadomość m2")).toBeVisible();
  });

  it("nie pokazuje skrzynki osoby, która zalogowała się w drugim oknie", async () => {
    openShell({
      [INBOX]: [inbox(0), inbox(1, ACCESS)],
      "GET auth/me": [ME, { ...ME, id: "2", full_name: "Jan Inny" }],
    });
    await screen.findByTitle("Anna Testowa");

    const list = await openWindow("Powiadomienia");

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/");
    });
    expect(await list.findByRole("status")).toBeVisible();
    expect(list.queryByText("Wiadomość m2")).toBeNull();
  });

  it("zmiana osoby przy otwartym oknie nie odsłania jej skrzynki po oznaczeniu", async () => {
    let who = ME;
    openShell({
      ...changing(inbox(1, ABOUT_CASE), inbox(1, ACCESS)),
      "GET auth/me": () => Response.json(who),
    });
    const list = await openWindow(/nowe: 1/);
    await ready(list);
    vi.mocked(leaveTo).mockClear();
    who = { ...ME, id: "2" };

    fireEvent.click(list.getByRole("button", { name: "Oznacz jako przeczytane" }));

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/");
    });
    expect(list.queryByText("Wiadomość m2")).toBeNull();
  });

  it("gdy nie wiadomo, kto czyta, nie ma wiadomości, tylko błąd", async () => {
    openShell({
      [INBOX]: inbox(1, ACCESS),
      "GET auth/me": [ME, refuse(400, "error"), ME],
    });
    await screen.findByTitle("Anna Testowa");
    const list = await openWindow(/nowe: 1/);

    expect(await list.findByRole("alert")).toBeVisible();
    expect(list.queryByText("Wiadomość m2")).toBeNull();
    fireEvent.click(list.getByRole("button", { name: "Wczytaj ponownie" }));

    expect(await list.findByText("Wiadomość m2")).toBeVisible();
  });
});
