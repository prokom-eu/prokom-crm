import { describe, expect, it } from "vitest";

import { isId } from "@/shared/isId";

import { mailtoOf, searchOf } from "../lib/customers";

describe("link do poczty", () => {
  it.each([
    ["anna@example.test", "mailto:anna@example.test"],
    ["a@example.test?bcc=b%40example.test", "mailto:a@example.test%3Fbcc%3Db%2540example.test"],
    ["a%40x.test?bcc=b&x=@example.test", "mailto:a%2540x.test%3Fbcc%3Db%26x%3D@example.test"],
  ])("z adresu %s nie dopisze odbiorcy", (email, href) => {
    expect(mailtoOf(email)).toBe(href);
  });
});

describe("pytanie o listę", () => {
  it("archiwum to stan karty, a nie jej rodzaj", () => {
    expect(searchOf("ARCHIVED", "hotel", "u1")).toEqual({ text: "hotel", state: "ARCHIVED" });
  });
});

describe("numer z adresu strony", () => {
  it.each([
    ["01a2bfce-4794-7404-8a38-4528106adcba", true],
    ["owners", false],
    ["", false],
    [["a"], false],
  ])("%s", (text, expected) => {
    expect(isId(text)).toBe(expected);
  });
});
