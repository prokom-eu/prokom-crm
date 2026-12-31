import { expect, test } from "@playwright/test";

import { FULL_MENU } from "../e2e/support/menu";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

const hours = (count: number) => new Date(Date.now() + count * 3_600_000).toISOString();
const thing = {
  kind: "CASE",
  step: "",
  needs_reaction: false,
  person_id: "x",
  person_name: "Paweł Próbny",
  customer: null,
  has_hidden_customer: false,
  phone: "",
  case: null,
  progress: null,
};
const about = (id: string, title: string) => ({
  id,
  title,
  case: { id, number: "S/2027/00001", title },
});
const progress = { version: 1, line: "BIZNES", kind: "SALE", stage_id: "b1", is_answered: false };
// Zmyślony dzień z każdą sytuacją: z prawdziwego API trzeba by czekać na upływ terminów.
const DAY = {
  items: [
    {
      ...thing,
      ...about("1", "Kasa fiskalna nie drukuje"),
      situation: "FAULT",
      until: hours(0.6),
      customer: { id: "k1", name: "Bistro Zmyślone" },
      phone: "+48600000000",
      progress,
    },
    {
      ...thing,
      ...about("2", "Laptopy do pracowni"),
      situation: "ANSWER",
      until: hours(1.4),
      customer: { id: "k2", name: "Szkoła Przykładowa" },
      person_id: null,
      person_name: "",
      progress,
    },
    {
      ...thing,
      kind: "DRAFT",
      id: "3",
      title: "Pan od kamer dzwoni trzeci raz",
      situation: "DRAFT",
      until: hours(-1),
      needs_reaction: true,
    },
    {
      ...thing,
      ...about("4", "Oddzwonić w sprawie umowy"),
      kind: "TASK",
      situation: "TODAY",
      until: hours(3),
      customer: { id: "k3", name: "Pensjonat Próbny" },
    },
    {
      ...thing,
      id: "5",
      kind: "TASK",
      title: "Zamówić anteny",
      situation: "TODAY",
      until: hours(4),
    },
    {
      ...thing,
      id: "6",
      kind: "TASK",
      title: "Spakować drukarkę",
      situation: "TODAY",
      until: hours(5),
    },
    {
      ...thing,
      ...about("7", "Przegląd kasy"),
      kind: "TASK",
      situation: "TOMORROW",
      until: hours(26),
      customer: { id: "k4", name: "Cukiernia Zmyślona" },
    },
  ],
  reaction: { answers: 0, promises: 0, drafts: 1 },
  done: [{ kind: "TASK", id: "8", title: "Wymiana rolki w kasie", case_id: null }],
  left_alone: [],
  has_more: false,
};

test("ekran Dziś", async ({ page }) => {
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  await page.route("**/api/v1/menu", (route) => route.fulfill({ json: FULL_MENU }));
  await page.route("**/api/v1/today", (route) => route.fulfill({ json: DAY }));
  await page.goto("/dzis");
  await expect(page.getByRole("heading", { name: "Kasa fiskalna nie drukuje" })).toBeVisible();
  await shoot(page, "dzis");

  const reaction = { answers: 0, promises: 0, drafts: 0 };
  await page.unroute("**/api/v1/today");
  await page.route("**/api/v1/today", (route) =>
    route.fulfill({ json: { ...DAY, items: DAY.items.slice(-1), reaction } }),
  );
  await page.reload();
  await expect(page.getByText("Wszystko załatwione")).toBeVisible();
  await shoot(page, "dzis-zalatwione");
});
