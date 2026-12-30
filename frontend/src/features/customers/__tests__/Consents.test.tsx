import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { companyToday } from "@/shared/format";

import { CustomerScreen } from "../components/CustomerScreen";
import { ANNA, button, fill, HOTEL, open, press } from "./openCustomers";

const CARD = "GET customers/k1";
const openCard = (more = {}) =>
  open(<CustomerScreen id="k1" />, {
    [CARD]: HOTEL,
    "GET customers/k1/timeline": { events: [], has_more: false },
    ...more,
  });

describe("zgody osoby", () => {
  it("zgoda zapisana dziś dotyczy numeru tej osoby i nie jest z przyszłości", async () => {
    const GIVE = "POST customers/people/o1/consents";
    const api = openCard({ [GIVE]: { id: "z2" } });
    const dialog = await press("Zapisz zgodę: Anna Zmyślona");
    fireEvent.click(dialog.getByRole("radio", { name: /^SMS: 600.000.000$/ }));
    fireEvent.click(dialog.getByRole("radio", { name: "Przypomnienia" }));
    fireEvent.click(dialog.getByRole("radio", { name: "Osobiście" }));
    fill("Wersja treści zgody", "2027-01");
    expect(dialog.getByLabelText("Kiedy")).toHaveValue(companyToday());

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz zgodę" }));

    await waitFor(() => {
      expect(api.bodies(GIVE)).toMatchObject([
        { channel: "SMS", given_for: ANNA.phone, purpose: "REMINDERS", source: "IN_PERSON" },
      ]);
    });
    const [{ given_at }] = api.bodies(GIVE) as [{ given_at: string }];
    expect(Date.parse(given_at)).toBeLessThanOrEqual(Date.now());
  });

  it("ponowiony zapis po zerwanej sieci wysyła dokładnie to samo", async () => {
    const GIVE = "POST customers/people/o1/consents";
    const lost = () => Promise.reject(new TypeError("Failed to fetch"));
    const api = openCard({ [GIVE]: [lost, { id: "z2" }] });
    const dialog = await press("Zapisz zgodę: Anna Zmyślona");
    fill("Wersja treści zgody", "2027-01");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz zgodę" }));
    await screen.findByRole("alert");
    await new Promise((resolve) => setTimeout(resolve, 5));
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz zgodę" }));

    await waitFor(() => {
      expect(api.bodies(GIVE)).toHaveLength(2);
    });
    expect(api.bodies(GIVE)[1]).toEqual(api.bodies(GIVE)[0]);
    expect(new Set(api.keys(GIVE)).size).toBe(1);
  });

  it("źródło i sprawę wybiera człowiek, a brak wyboru widać przy polu", async () => {
    const GIVE = "POST customers/people/o1/consents";
    const errors = { source: ["x"], purpose: ["x"] };
    openCard({ [GIVE]: refuse(400, "invalid", { errors }) });
    const dialog = await press("Zapisz zgodę: Anna Zmyślona");
    expect(dialog.getByRole("radio", { name: "Osobiście" })).not.toBeChecked();
    fill("Wersja treści zgody", "2027-01");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz zgodę" }));

    expect(await dialog.findByText("Wybierz, jak się zgodził.")).toBeVisible();
    expect(dialog.getByText("Wybierz, w jakiej sprawie.")).toBeVisible();
  });

  it("zgoda skończona przez nowy adres mówi dlaczego i nie da się jej cofnąć", async () => {
    const [consent] = ANNA.consents;
    const ended = { ...consent, withdrawn_at: "2026-12-20T09:00:00Z", ended_by_new_address: true };
    openCard({ [CARD]: { ...HOTEL, people: [{ ...ANNA, consents: [ended] }] } });

    expect(await screen.findByText(/bo zmienił się numer albo adres/)).toBeVisible();
    expect(screen.queryByRole("button", { name: /^Cofnij/ })).not.toBeInTheDocument();
  });

  it("na karcie z archiwum zgodę można tylko cofnąć", async () => {
    const api = openCard({
      [CARD]: { ...HOTEL, state: "ARCHIVED" },
      "DELETE customers/consents/z1": done,
    });

    const dialog = await press("Cofnij: E-mail: Przypomnienia");
    expect(screen.queryByText("Zapisz zgodę")).not.toBeInTheDocument();
    fireEvent.click(dialog.getByRole("button", { name: "Cofnij zgodę" }));

    await waitFor(() => {
      expect(api.keys("DELETE customers/consents/z1")).toHaveLength(1);
    });
  });

  it("mówi, na co i jak osoba się zgodziła, i uprzedza przed zmianą numeru", async () => {
    openCard();

    expect(await screen.findByText(/Osobiście, treść 2026-12/)).toBeVisible();
    fireEvent.click(await button("Popraw: Anna Zmyślona"));

    expect(await screen.findAllByText(/Zmiana kończy zgody/)).toHaveLength(2);
  });
});
