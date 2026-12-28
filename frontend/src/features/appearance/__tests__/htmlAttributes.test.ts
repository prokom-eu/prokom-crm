import { describe, expect, it } from "vitest";

import { applyToPage, htmlAttributes } from "../lib/htmlAttributes";
import { USUAL_LOOK } from "../lib/preferences";

const chosen = {
  theme: "dark",
  palette: "ocean",
  text_size: "largest",
  menu_width: 420,
  menu_collapsed: true,
} as const;

describe("osobisty wygląd na znaczniku strony", () => {
  it("opisuje każde ustawienie", () => {
    expect(htmlAttributes(chosen)).toEqual({
      "data-theme": "dark",
      "data-palette": "ocean",
      "data-text": "largest",
      "data-menu": "collapsed",
      style: { "--menu-width": "420px" },
    });
  });

  it("zmiana w przeglądarce daje to samo, co strona z serwera", () => {
    const page = document.createElement("html");

    applyToPage(page, USUAL_LOOK);
    applyToPage(page, chosen);

    const { style, ...attributes } = htmlAttributes(chosen);
    for (const [name, value] of Object.entries(attributes))
      expect(page).toHaveAttribute(name, value);
    expect(page.style.getPropertyValue("--menu-width")).toBe(style["--menu-width"]);
  });
});
