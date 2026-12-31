import { fireEvent, render, screen, within } from "@testing-library/react";

import { Providers } from "@/app/providers";
import { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { CHOICES } from "@/features/cases/__tests__/openCases";
import { ME } from "@/features/shell/__tests__/openShell";

import { CaptureProvider, useCapture } from "../components/CaptureProvider";
import { DraftsScreen } from "../components/DraftsScreen";
import { WITH_CAPTURE } from "./openCapture";

export const LIST = "GET drafts";
export const DRAFT = {
  id: "d1",
  version: 1,
  state: "OPEN",
  text: "Pan z pensjonatu chce kamery",
  phone: "600 000 000",
  waits_today: true,
  captured_at: "2026-12-30T09:00:00Z",
  author_id: ME.id,
  author_name: "Anna Testowa",
  holder_id: ME.id,
  holder_name: "Anna Testowa",
  reason: "",
  result: null,
  files: [{ id: "f1", name: "wizytowka.jpg", media_type: "image/jpeg" }],
  missing: ["CONTACT"],
  nips: ["1234563218"],
  phones: ["+48600000000"],
  customers: [{ id: "k1", name: "Pensjonat Zmyślony" }],
};
export const page = (...drafts: object[]) => ({ drafts, has_more: false });
export const SELLER = [
  "capture.use",
  "cases.view",
  "cases.edit",
  "customers.view",
  "customers.edit",
  "tasks.view",
  "tasks.edit",
];

/** Przycisk z ramy panelu. */
function Opener() {
  const { canCapture, open } = useCapture();
  return (
    canCapture && (
      <button
        onClick={() => {
          open();
        }}
      >
        Szybki zapis
      </button>
    )
  );
}

export function openDrafts(
  answers: Parameters<typeof fakeApi>[0] = {},
  permissions: string[] = SELLER,
) {
  const api = fakeApi({
    "GET menu": WITH_CAPTURE,
    "GET auth/me": { ...ME, permissions },
    "GET cases/choices": CHOICES,
    "GET drafts/reminder-hour": { at: "16:00" },
    [LIST]: page(DRAFT),
    ...answers,
  });
  render(
    <Providers>
      <CaptureProvider>
        <Opener />
        <DraftsScreen />
      </CaptureProvider>
    </Providers>,
  );
  return api;
}

export const drafts = async (name = "Do uzupełnienia") =>
  within(await screen.findByRole("list", { name }));

/** Okno otwarte przyciskiem z karty szkicu. */
export async function openDialog(name: string, list?: string) {
  fireEvent.click(await (await drafts(list)).findByRole("button", { name }));
  return within(await screen.findByRole("dialog"));
}
