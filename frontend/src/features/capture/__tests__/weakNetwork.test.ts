import { describe, expect, it, vi } from "vitest";

import type { Server } from "../lib/queue";
import { memoryStore } from "../lib/waiting";
import { ANNA, noNetwork, noteAt, photo, refused, setUp } from "./openQueue";

describe("kolejka przy słabej sieci", () => {
  it("jeden zapis, który stale pada, nie zatrzymuje nowszych", async () => {
    const { queue, calls } = setUp({
      saveNote: ({ key }) =>
        key === "n1" ? Promise.reject(refused(500)) : Promise.resolve("draft"),
    });
    await queue.add(noteAt(1));
    await queue.add(noteAt(2));

    await queue.send(ANNA);

    expect(calls).toEqual(["sent"]);
    expect(queue.current().waiting.map(({ key }) => key)).toEqual(["n1"]);
    expect([...queue.current().late]).toEqual(["n1"]);
  });

  it("teksty idą przed zdjęciami, które potrafią trwać minutami", async () => {
    const { queue, calls } = setUp();
    await queue.add(noteAt(1, { photos: [photo("a"), photo("b")] }));
    await queue.add(noteAt(2));

    await queue.send(ANNA);

    expect(calls.filter((call) => call !== "sent")).toEqual([
      "n1",
      "n2",
      "draft-n1/a",
      "draft-n1/b",
    ]);
  });

  it("zdjęcie, którego serwer nie przyjął, nie zatrzymuje dobrych", async () => {
    const savePhoto = vi.fn<Server["savePhoto"]>((_draft, { key }) =>
      key === "zle" ? Promise.reject(refused(400)) : Promise.resolve(),
    );
    const { queue } = setUp({ savePhoto });
    await queue.add(noteAt(1, { photos: [photo("zle"), photo("dobre")] }));

    await queue.send(ANNA);

    expect(queue.current().waiting).toMatchObject([
      { draftId: "draft-n1", photos: [{ key: "zle", refusal: "Nie da się" }] },
    ]);
    savePhoto.mockResolvedValue();
    await queue.retry("n1");
    await queue.send(ANNA);
    expect(queue.current().waiting).toEqual([]);
  });

  it("po długim wysyłaniu idzie jedna zaległa próba, a nie wszystkie", async () => {
    const whoAmI = vi.fn<Server["whoAmI"]>(noNetwork);
    const { queue } = setUp({ whoAmI });
    await queue.add(noteAt(1));

    await Promise.all(Array.from({ length: 10 }, () => queue.send(ANNA)));

    expect(whoAmI).toHaveBeenCalledTimes(2);
  });

  it("błąd odczytu po udanym zapisie nie każe zapisywać drugi raz", async () => {
    const store = memoryStore();
    const { queue } = setUp({}, store);
    vi.spyOn(store, "all").mockRejectedValueOnce(new Error("closed"));

    await queue.add(noteAt(1));

    expect(queue.current().waiting).toEqual([noteAt(1)]);
  });
});

describe("czyj to zapis", () => {
  it("gdy w trakcie wysyłania zaloguje się ktoś inny, reszta zostaje", async () => {
    const whoAmI = vi.fn<Server["whoAmI"]>().mockResolvedValueOnce(ANNA).mockResolvedValue("jan");
    const { queue, calls } = setUp({ whoAmI });
    await queue.add(noteAt(1));
    await queue.add(noteAt(2));

    await queue.send(ANNA);

    expect(calls).toEqual(["n1", "sent"]);
    expect(queue.current().waiting).toEqual([noteAt(2)]);
    expect(queue.current().needsLogin).toBe(true);
  });

  it("koniec sesji prosi o logowanie, a po nim zapis wychodzi", async () => {
    const whoAmI = vi.fn<Server["whoAmI"]>().mockRejectedValueOnce(refused(401));
    const { queue } = setUp({ whoAmI: whoAmI.mockResolvedValue(ANNA) });
    await queue.add(noteAt(1));

    await queue.send(ANNA);
    expect(queue.current().needsLogin).toBe(true);
    await queue.send(ANNA);

    expect(queue.current()).toMatchObject({ waiting: [], needsLogin: false });
  });

  it("wysyłanie w tle mówi o tym serwerowi, a kliknięcie jest pracą", async () => {
    const saveNote = vi.fn<Server["saveNote"]>().mockResolvedValue("d1");
    const { queue } = setUp({ saveNote });
    await queue.add(noteAt(1));
    await queue.send(ANNA);
    await queue.add(noteAt(2));
    await queue.send(ANNA, { isInBackground: false });

    expect(saveNote.mock.calls.map(([, asking]) => asking.isInBackground)).toEqual([true, false]);
  });
});
