import { describe, expect, it } from "vitest";

import { answerOf, ApiProblem } from "../problem";

const response = (status: number) => new Response(null, { status });

describe("odpowiedź API", () => {
  it("oddaje dane", async () => {
    const answer = Promise.resolve({ data: { theme: "dark" }, response: response(200) });

    expect(await answerOf(answer)).toEqual({ theme: "dark" });
  });

  it("zamienia odmowę w błąd z kodem, tytułem i polami", async () => {
    const problem = {
      type: "about:blank",
      title: "Popraw dane.",
      status: 400,
      code: "validation_error",
      errors: { theme: ["Nieznana wartość."] },
      retry_after: 30,
    };

    const refused = answerOf(Promise.resolve({ error: problem, response: response(400) }));

    await expect(refused).rejects.toMatchObject({
      status: 400,
      code: "validation_error",
      message: "Popraw dane.",
      errors: { theme: ["Nieznana wartość."] },
      retryAfter: 30,
    });
  });

  it("mówi, czego brakuje i kto był pierwszy", async () => {
    const missing = [{ rule: "HAS_NIP", message: "Dodaj NIP klienta" }];
    const refused = answerOf(
      Promise.resolve({ error: { missing, owner: "Jan" }, response: response(409) }),
    );

    await expect(refused).rejects.toMatchObject({ missing, owner: "Jan" });
  });

  it("znosi odpowiedź, która nie jest opisem błędu, np. stronę serwera pośredniego", async () => {
    const refused = answerOf(Promise.resolve({ error: "<html>", response: response(502) }));

    await expect(refused).rejects.toBeInstanceOf(ApiProblem);
    await expect(refused).rejects.toMatchObject({ status: 502, code: "unknown" });
  });
});
