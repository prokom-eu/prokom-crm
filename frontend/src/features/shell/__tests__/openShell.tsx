import { render } from "@testing-library/react";

import { Providers } from "@/app/providers";
import { USUAL_LOOK } from "@/features/appearance/lib/preferences";
import { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { MENU } from "@/features/menu/__tests__/menuSample";

import { Shell } from "../components/Shell";

export const ME = {
  id: "1",
  email: "anna@example.test",
  full_name: "Anna Testowa",
  role: "SALES",
  permissions: [],
  lines: [],
};

const NO_NEWS = { unread: 0, items: [] };

/** Cała rama panelu z odpowiedziami API. Test sam podstawia `next/navigation`. */
export function openShell(answers: Parameters<typeof fakeApi>[0] = {}, look = USUAL_LOOK) {
  const api = fakeApi({
    "GET menu": MENU,
    "GET auth/me": ME,
    "GET notifications": NO_NEWS,
    ...answers,
  });
  render(
    <Providers preferences={look}>
      <Shell>
        <input aria-label="Pole na ekranie" />
      </Shell>
    </Providers>,
  );
  return api;
}
