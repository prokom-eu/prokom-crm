import { fireEvent, screen, within } from "@testing-library/react";
import { vi } from "vitest";

import type { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { MENU } from "@/features/menu/__tests__/menuSample";
import { ME, openShell } from "@/features/shell/__tests__/openShell";

import { useCapture } from "../components/CaptureProvider";

const [today, ...others] = MENU.areas;
/** Menu osoby, która ma Szybki zapis. */
export const WITH_CAPTURE = {
  areas: [
    {
      ...today,
      items: [
        ...(today?.items ?? []),
        { module: "capture", label: "Do uzupełnienia", path: "/szybko" },
      ],
    },
    ...others,
  ],
};
export const SAVE = "POST drafts";
export const noNetwork = () => Promise.reject(new TypeError("Failed to fetch"));

export const openPanel = (answers: Parameters<typeof fakeApi>[0] = {}) =>
  openShell({ "GET menu": WITH_CAPTURE, "GET auth/me": ME, [SAVE]: { id: "d1" }, ...answers });

/** Okno zapisu otwarte przyciskiem z telefonu. */
export async function openCapture() {
  const phone = screen.getByRole("navigation", { name: "Skróty" });
  fireEvent.click(await within(phone).findByRole("button", { name: "Szybki zapis" }));
  return within(await screen.findByRole("dialog", { name: "Szybki zapis" }));
}

export const write = (label: string, value: string) => {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
};

export const save = () => {
  fireEvent.click(screen.getByRole("button", { name: "Zapisz" }));
};

/** Telefon bez zasięgu: przeglądarka wie o tym, a zapytania padają. */
export function goOffline() {
  const online = vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  fireEvent(window, new Event("offline"));
  return () => {
    online.mockReturnValue(true);
    fireEvent(window, new Event("online"));
    online.mockRestore();
  };
}

/** Przycisk z ramy panelu. */
export function Opener() {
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
