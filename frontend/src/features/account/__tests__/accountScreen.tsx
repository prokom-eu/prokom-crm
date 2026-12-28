import { fireEvent, render, screen, within } from "@testing-library/react";

import { Providers } from "@/app/providers";
import { fakeApi, refuse } from "@/features/auth/__tests__/fakeApi";
import { ConfirmationProvider } from "@/features/auth/components/ConfirmationProvider";

import { AccountScreen } from "../components/AccountScreen";

export const ME = {
  id: "1",
  email: "anna@example.test",
  full_name: "Anna Testowa",
  role: "SALES",
  permissions: [],
  lines: [],
};
export const LAPTOP = { id: "k1", name: "Laptop w biurze", created_at: "2027-01-14T09:00:00Z" };
export const LOGGED_IN = { state: "logged_in", methods: ["totp", "recovery_code"] };
export const confirmFirst = refuse(403, "confirmation_required");

export function open(answers: Parameters<typeof fakeApi>[0]) {
  const api = fakeApi({ "GET auth/me": ME, "GET auth/passkeys": [[LAPTOP], []], ...answers });
  render(
    <Providers>
      <ConfirmationProvider>
        <AccountScreen />
      </ConfirmationProvider>
    </Providers>,
  );
  return api;
}
export const press = (
  name: string | RegExp,
  inside = screen as Pick<typeof screen, "getByRole">,
) => {
  fireEvent.click(inside.getByRole("button", { name }));
};
export async function confirmWithCode() {
  const dialog = await screen.findByRole("dialog", { name: "Potwierdź, że to Ty" });
  fireEvent.change(within(dialog).getByLabelText("Sześć cyfr z telefonu"), {
    target: { value: "123456" },
  });
  press("Potwierdź", within(dialog));
}
