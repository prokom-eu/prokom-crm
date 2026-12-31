import { act, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { openShell } from "./openShell";

vi.mock("next/navigation", () => ({
  usePathname: () => "/wiecej",
  useRouter: () => ({ push: vi.fn() }),
}));

describe("telefon", () => {
  it("ma na dole „Dziś”, pierwsze ekrany z API i „Więcej”", async () => {
    openShell();
    const bar = screen.getByRole("navigation", { name: "Skróty" });

    await within(bar).findByRole("link", { name: "Sprawy" });
    const names = within(bar)
      .getAllByRole("link")
      .map((link) => link.textContent);
    expect(names).toEqual(["Przegląd dnia", "Sprawy", "Klienci", "Więcej"]);
    expect(within(bar).getByRole("link", { name: "Więcej" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });
});

describe("brak internetu", () => {
  it("jest widoczny na każdym ekranie i znika po powrocie", () => {
    openShell();
    expect(screen.queryByText(/Nie ma internetu/)).not.toBeInTheDocument();

    const online = vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
    act(() => {
      window.dispatchEvent(new Event("offline"));
    });
    expect(screen.getByText(/Nie ma internetu/)).toBeInTheDocument();

    online.mockReturnValue(true);
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    expect(screen.queryByText(/Nie ma internetu/)).not.toBeInTheDocument();
    online.mockRestore();
  });
});
