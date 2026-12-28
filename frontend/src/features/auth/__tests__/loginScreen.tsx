import { fireEvent, render, screen } from "@testing-library/react";

import { Providers } from "@/app/providers";

import { LoginFlow } from "../components/LoginFlow";
import type { Session } from "../server";

export const NOBODY: Session = { state: "anonymous", methods: [] };

export function open(session: Session = NOBODY, sessionEnded = false) {
  render(
    <Providers>
      <LoginFlow session={session} returnTo="/wyglad" sessionEnded={sessionEnded} />
    </Providers>,
  );
}
export const fill = (label: string, value: string) => {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
};
export const press = (name: string) => {
  fireEvent.click(screen.getByRole("button", { name }));
};
