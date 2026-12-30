import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { button, openCase, press } from "@/features/cases/__tests__/openCase";

const COMMENTS = "GET tasks/cases/c1/comments";
const comment = (id: string, text: string) => ({
  id,
  text,
  author_id: "2",
  author_name: "Jan Próbny",
  created_at: "2026-12-29T09:00:00Z",
});
describe("komentarze", () => {
  it("są od najnowszych i doczytują starsze", async () => {
    const api = openCase({
      [COMMENTS]: [
        { comments: [comment("k2", "Nowszy")], has_more: true },
        { comments: [comment("k1", "Starszy")], has_more: false },
      ],
    });
    expect(await screen.findByText("Nowszy")).toBeVisible();

    fireEvent.click(await button("Pokaż starsze"));

    expect(await screen.findByText("Starszy")).toBeVisible();
    expect(api.queries(COMMENTS)).toEqual(["", "?before=k2"]);
  });

  it("dodaje komentarz i powiadamia wskazane osoby", async () => {
    const api = openCase({ "POST tasks/cases/c1/comments": { id: "k9" } });
    const dialog = await press("Dodaj komentarz");
    fireEvent.change(dialog.getByLabelText("Komentarz"), {
      target: { value: "Klient woli termin po feriach" },
    });
    fireEvent.click(await dialog.findByRole("checkbox", { name: "Jan Próbny" }));
    expect(dialog.queryByRole("checkbox", { name: "Paulina Próbna" })).not.toBeInTheDocument();

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj" }));

    expect(await screen.findByText("Komentarz dodany")).toBeVisible();
    expect(api.bodies("POST tasks/cases/c1/comments")).toEqual([
      { text: "Klient woli termin po feriach", mentioned: ["2"] },
    ]);
  });
});
