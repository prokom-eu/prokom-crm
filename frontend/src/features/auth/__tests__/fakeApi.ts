import { vi } from "vitest";

type Answer = object | (() => Response | Promise<Response>);

interface Sent {
  call: string;
  body: unknown;
  key: string | null;
  query: string;
  /** Nie przedłuża sesji. */
  isInBackground: boolean;
}

/** API z gotowymi odpowiedziami. Nieznane pytanie wywraca test, zamiast przejść po cichu. */
export function fakeApi(answers: Record<string, Answer | Answer[]>) {
  const sent: Sent[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    const call = `${request.method} ${new URL(request.url).pathname.replace("/api/v1/", "")}`;
    // Pliku z jsdom nie da się odczytać. Jego treść sprawdzają testy w przeglądarce.
    const isFile = request.headers.get("Content-Type")?.startsWith("multipart/");
    const text = isFile ? "" : await request.text();
    sent.push({
      call,
      body: text ? (JSON.parse(text) as unknown) : undefined,
      query: new URL(request.url).search,
      key: request.headers.get("Idempotency-Key"),
      isInBackground: request.headers.get("X-Session-Prolong") === "no",
    });
    const planned = answers[call];
    const answer = Array.isArray(planned) ? (planned.shift() as Answer | undefined) : planned;
    if (answer === undefined) throw new Error(`Unexpected call: ${call}`);
    return typeof answer === "function"
      ? (answer as () => Response | Promise<Response>)()
      : Response.json(answer);
  });
  return {
    sent,
    keys: (call: string) => sent.filter((one) => one.call === call).map((one) => one.key),
    queries: (call: string) => sent.filter((one) => one.call === call).map((one) => one.query),
    bodies: (call: string) => sent.filter((one) => one.call === call).map((one) => one.body),
  };
}

export const refuse =
  (status: number, code: string, more: object = {}) =>
  () =>
    Response.json({ code, title: code, ...more }, { status });
export const done = () => new Response(null, { status: 204 });
