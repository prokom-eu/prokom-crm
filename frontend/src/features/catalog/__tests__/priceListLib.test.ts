import { expect, it } from "vitest";

import { amountToApi, formatMinutes } from "../lib/priceList";

it.each([
  [0, "0 min"],
  [45, "45 min"],
  [60, "1 godz."],
  [90, "1,5 godz."],
  [80, "1 godz. 20 min"],
])("%i minut to %s", (minutes, text) => {
  expect(formatMinutes(minutes)).toBe(text);
});

it.each([
  ["150", "150"],
  ["1 250,50 zł", "1250.50"],
  ["99.90", "99.90"],
])("kwota „%s” idzie do API jako %s", (typed, sent) => {
  expect(amountToApi(typed)).toBe(sent);
});
