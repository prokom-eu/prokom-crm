import { focusManager } from "@tanstack/react-query";
import { act, fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { NO_WORK, openCase } from "@/features/cases/__tests__/openCase";
import { button, press } from "@/features/customers/__tests__/openCustomers";
import { ME } from "@/features/shell/__tests__/openShell";

import { MINE, NOTHING, openTasks } from "./openTasks";
import { TASK } from "./works";

const SAVE = "PUT tasks/t1";
const CHANGE = "Popraw: Zamówić anteny";
const type = (field: HTMLElement, value: string) => {
  fireEvent.change(field, { target: { value } });
};

describe("nowe zadanie", () => {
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

  it("może dotyczyć klienta i nie obiecuje, że da się go dodać później", async () => {
    const api = openTasks({
      "POST tasks": { id: "t9" },
      "POST customers/search": {
        rows: [
          {
            id: "k1",
            kind: "COMPANY",
            name: "Hotel Zmyślony",
            city: "",
            lines: ["BIZNES"],
            owner_name: "",
          },
        ],
        has_more: false,
      },
    });
    const dialog = await press("Nowe zadanie");
    expect(dialog.queryByText(/później/)).not.toBeInTheDocument();
    type(dialog.getByLabelText("Co zrobić"), "Oddzwonić");
    type(dialog.getByLabelText("Do kiedy"), "2099-01-08T10:00");
    type(dialog.getByLabelText("Klient"), "Hotel");
    fireEvent.click(await dialog.findByRole("button", { name: "Hotel Zmyślony" }));

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj" }));

    expect(await screen.findByText("Zadanie dodane")).toBeVisible();
    expect(api.bodies("POST tasks")[0]).toMatchObject({ about: { customer_id: "k1" } });
  });

  it("bez prawa do klientów nie pyta o klienta", async () => {
    openTasks({}, ["tasks.view", "tasks.edit"]);
    const dialog = await press("Nowe zadanie");

    expect(dialog.queryByLabelText("Klient")).not.toBeInTheDocument();
  });
});

describe("poprawianie zadania", () => {
  it("przekłada termin", async () => {
    const api = openTasks({ [SAVE]: done });
    const dialog = await press(CHANGE);
    type(dialog.getByLabelText("Do kiedy"), "2099-02-01T12:00");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Zadanie zapisane")).toBeVisible();
    expect(api.bodies(SAVE)[0]).toMatchObject({ task: { due_at: "2099-02-01T11:00:00.000Z" } });
  });

  it("przepisuje zadanie, a termin bez zmian wysyła co do sekundy", async () => {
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

  it("okno zostaje z tekstem, gdy zadanie przejdzie do innej części listy", async () => {
    const moved = { ...TASK, version: 2, due_at: "2020-01-08T09:00:00Z" };
    openTasks({
      [MINE]: [
        { ...NOTHING, tasks: [TASK] },
        { ...NOTHING, tasks: [moved] },
      ],
    });
    const dialog = await press(CHANGE);
    type(dialog.getByLabelText("Co zrobić"), "Zamówić cztery anteny");

    act(() => {
      focusManager.setFocused(false);
      focusManager.setFocused(true);
    });

    expect(await screen.findByText(/po terminie/)).toBeInTheDocument();
    expect(dialog.getByLabelText("Co zrobić")).toHaveValue("Zamówić cztery anteny");
  });

  const finished = refuse(409, "task_done", { title: "To zadanie jest już zrobione." });

  it("okno mówi, że ktoś już skończył zadanie, choć zniknęło z listy", async () => {
    openTasks({ [MINE]: [{ ...NOTHING, tasks: [TASK] }, NOTHING], [SAVE]: finished });
    const dialog = await press(CHANGE);
    type(dialog.getByLabelText("Co zrobić"), "Zamówić cztery anteny");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await dialog.findByText("To zadanie jest już zrobione.")).toBeVisible();
    expect(await screen.findByText("Nic nie czeka na zrobienie.")).toBeInTheDocument();
    expect(dialog.getByLabelText("Co zrobić")).toHaveValue("Zamówić cztery anteny");
  });

  it("na karcie sprawy działa tak samo i proponuje osoby z jej linii", async () => {
    const after = { ...TASK, done_at: "2026-12-30T09:00:00Z" };
    openCase({
      "GET tasks/cases/c1": [
        { ...NO_WORK, tasks: [TASK] },
        { ...NO_WORK, tasks: [after] },
      ],
      [SAVE]: finished,
    });
    fireEvent.click(await button(CHANGE));
    const dialog = within(await screen.findByRole("dialog"));
    expect(await dialog.findByRole("radio", { name: "Jan Próbny" })).toBeChecked();
    expect(dialog.queryByRole("radio", { name: "Ewa Zmyślona" })).not.toBeInTheDocument();

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await dialog.findByText("To zadanie jest już zrobione.")).toBeVisible();
    expect(await screen.findByText("zrobione")).toBeInTheDocument();
    expect(dialog.getByLabelText("Co zrobić")).toHaveValue("Zamówić anteny");
  });
});
