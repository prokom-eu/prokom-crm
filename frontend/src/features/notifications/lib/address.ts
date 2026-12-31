import type { Message } from "../api";

const SCREENS: Record<string, string> = { case: "/sprawy", customer: "/klienci" };

/** Gdzie prowadzi wiadomość. Zmiana dostępu albo modułu nie ma swojego ekranu. */
export function addressOf({ subject }: Message): string | undefined {
  const screen = subject && SCREENS[subject.kind];
  return screen ? `${screen}/${subject.id}` : undefined;
}
