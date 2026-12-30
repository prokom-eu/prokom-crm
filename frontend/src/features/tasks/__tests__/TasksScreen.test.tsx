import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { OWNERS } from "@/features/cases/__tests__/openCase";
import { button, open, press } from "@/features/customers/__tests__/openCustomers";
import { ME } from "@/features/shell/__tests__/openShell";

import { TasksScreen } from "../components/TasksScreen";
import { splitByDay } from "../lib/tasks";
import { PROMISE, TASK } from "./works";

const MINE = "GET tasks/mine";
const LATE = { ...TASK, id: "t2", title: "Oddać laptop", due_at: "2020-01-08T09:00:00Z" };
const NOTHING = { tasks: [], broken_promises: [], has_more: false };
const EDITOR = ["tasks.view", "tasks.edit", "customers.view"];
const openTasks = (answers: Parameters<typeof open>[1] = {}, permissions = EDITOR) =>
  open(
    <TasksScreen />,
    { [MINE]: { ...NOTHING, tasks: [LATE, TASK] }, "GET cases/owners": OWNERS, ...answers },
    permissions,
  );
const type = (field: HTMLElement, value: string) => {
  fireEvent.change(field, { target: { value } });
};
const list = async (name: string) => within(await screen.findByRole("list", { name }));

describe("podział na dni", () => {
  it("na dziś są też spóźnione, a dzień kończy się o północy w firmie", () => {
    const at = (due_at: string) => ({ ...TASK, due_at }) as Parameters<typeof splitByDay>[0][0];
    const [late, evening, tomorrow] = [
      at("2027-01-05T09:00:00Z"),
      at("2027-01-08T22:59:00Z"),
      at("2027-01-08T23:00:00Z"),
    ];

    expect(splitByDay([late, evening, tomorrow], new Date("2027-01-08T08:00:00Z"))).toEqual({
      today: [late, evening],
      later: [tomorrow],
    });
  });
});

describe("lista zadań", () => {
  it("dzieli na dziś i później i prowadzi do sprawy", async () => {
    openTasks();

    const today = await list("Na dziś");
    expect(today.getByText("Oddać laptop")).toBeVisible();
    expect(today.getByText(/po terminie/)).toBeVisible();
    const later = await list("Później");
    expect(later.getByRole("link", { name: "Zasięg" })).toHaveAttribute("href", "/sprawy/c1");
    expect(screen.queryByRole("heading", { name: "Niedotrzymane obietnice" })).toBeNull();
  });

  it("niedotrzymana obietnica czeka na oznaczenie", async () => {
    const api = openTasks({
      [MINE]: [{ ...NOTHING, broken_promises: [PROMISE] }, NOTHING],
      "POST promises/p1/kept": done,
    });

    fireEvent.click(await button("Dotrzymane: Oddzwonię w środę"));

    await waitFor(() => {
      expect(screen.queryByText("Oddzwonię w środę")).not.toBeInTheDocument();
    });
    expect(api.bodies("POST promises/p1/kept")).toHaveLength(1);
  });

  it("dodaje zadanie bez sprawy, domyślnie dla siebie", async () => {
    const api = openTasks({ "POST tasks": { id: "t9" } });
    const dialog = await press("Nowe zadanie");
    type(dialog.getByLabelText("Co zrobić"), "Zamówić papier do kas");
    type(dialog.getByLabelText("Do kiedy"), "2099-01-08T10:00");
    expect(await dialog.findByRole("radio", { name: "Paulina Próbna" })).toBeChecked();
    expect(dialog.getByRole("radio", { name: "Ewa Zmyślona" })).toBeVisible();

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj" }));

    expect(await screen.findByText("Zadanie dodane")).toBeVisible();
    expect(api.bodies("POST tasks")).toEqual([
      {
        about: null,
        task: {
          title: "Zamówić papier do kas",
          assignee_id: ME.id,
          due_at: "2099-01-08T09:00:00.000Z",
        },
      },
    ]);
  });

  it("przekłada i przepisuje zadanie, a termin bez zmian wysyła co do sekundy", async () => {
    const exact = { ...TASK, due_at: "2099-01-08T09:00:25Z" };
    const api = openTasks({ [MINE]: { ...NOTHING, tasks: [exact] }, "PUT tasks/t1": done });
    const dialog = await press("Popraw: Zamówić anteny");
    fireEvent.click(await dialog.findByRole("radio", { name: "Ewa Zmyślona" }));

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Zadanie zapisane")).toBeVisible();
    expect(api.bodies("PUT tasks/t1")).toEqual([
      {
        version: 1,
        task: { title: "Zamówić anteny", assignee_id: "3", due_at: "2099-01-08T09:00:25Z" },
      },
    ]);
  });

  it("zmianę w tym samym czasie da się wczytać", async () => {
    const newer = { ...NOTHING, tasks: [{ ...TASK, version: 2, title: "Zamówić dwie anteny" }] };
    openTasks({
      [MINE]: [{ ...NOTHING, tasks: [TASK] }, newer],
      "PUT tasks/t1": refuse(409, "task_changed", { title: "Ktoś to właśnie zmienił." }),
    });
    const dialog = await press("Popraw: Zamówić anteny");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    fireEvent.click(await dialog.findByRole("button", { name: "Wczytaj aktualne dane" }));

    expect(dialog.getByLabelText("Co zrobić")).toHaveValue("Zamówić dwie anteny");
  });

  it("pusta lista mówi, że to dobrze", async () => {
    openTasks({ [MINE]: NOTHING });

    expect(await screen.findByText("Nic nie czeka na zrobienie.")).toBeVisible();
    expect(screen.queryByRole("heading", { name: "Później" })).not.toBeInTheDocument();
  });

  it("bez prawa do zmian lista jest do czytania", async () => {
    openTasks({}, ["tasks.view"]);
    expect(await screen.findByText("Oddać laptop")).toBeVisible();
    expect(screen.queryAllByRole("button")).toEqual([]);
  });

  it("odmowa wygląda jak zły adres", async () => {
    openTasks({ [MINE]: refuse(403, "permission_denied") });

    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });
});
