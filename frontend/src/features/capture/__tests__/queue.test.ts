import { describe, expect, it, vi } from "vitest";

import type { Server } from "../lib/queue";
import { ANNA, noNetwork, noteAt, photo, refused, setUp } from "./openQueue";

describe("kolejka szybkiego zapisu", () => {
  it("wysyła od najstarszego, każdy raz, i nic po sobie nie zostawia", async () => {
    const { queue, calls } = setUp();
    await queue.add(noteAt(2));
    await queue.add(noteAt(1));

    await Promise.all([queue.send(ANNA), queue.send(ANNA)]);

    expect(calls).toEqual(["n1", "sent", "n2", "sent"]);
    expect(queue.current().waiting).toEqual([]);
  });

  it("bez sieci zapis zostaje i idzie z tym samym kluczem i treścią", async () => {
    const saveNote = vi.fn<Server["saveNote"]>().mockImplementationOnce(noNetwork);
    saveNote.mockResolvedValue("d1");
    const { queue } = setUp({ saveNote });
    await queue.add(noteAt(1));

    await queue.send(ANNA);
    expect(queue.current().waiting).toHaveLength(1);
    await queue.send(ANNA);

    expect(queue.current().waiting).toEqual([]);
    const [first, second] = saveNote.mock.calls.map(([one]) => one);
    expect(second).toEqual(first);
  });

  it("po zerwaniu w połowie zdjęć nie wysyła drugi raz tego, co już doszło", async () => {
    const savePhoto = vi.fn<Server["savePhoto"]>().mockResolvedValueOnce(undefined);
    savePhoto.mockImplementationOnce(noNetwork).mockResolvedValue(undefined);
    const { queue, calls } = setUp({ savePhoto });
    await queue.add(noteAt(1, { photos: [photo("a"), photo("b")] }));

    await queue.send(ANNA);
    expect(queue.current().waiting[0]).toMatchObject({ draftId: "draft-n1" });
    await queue.send(ANNA);

    expect(calls).toEqual(["n1", "sent", "sent", "sent"]);
    expect(savePhoto.mock.calls.map(([draft, { key }]) => [draft, key])).toEqual([
      ["draft-n1", "a"],
      ["draft-n1", "b"],
      ["draft-n1", "b"],
    ]);
    expect(queue.current().waiting).toEqual([]);
  });

  it.each([
    [500, "server_error"],
    [503, "unavailable"],
    [429, "throttled"],
    [408, "timeout"],
    [401, "not_authenticated"],
    [403, "csrf_failed"],
    [409, "draft_of_other_person"],
  ])("po odpowiedzi %i %s czeka na następną próbę", async (status, code) => {
    const { queue } = setUp({ saveNote: () => Promise.reject(refused(status, code)) });
    await queue.add(noteAt(1));

    await queue.send(ANNA);

    expect(queue.current().waiting).toEqual([noteAt(1)]);
  });

  it("odmowa zostaje przy zapisie, nie blokuje następnych i czeka na decyzję", async () => {
    const saveNote = vi.fn<Server["saveNote"]>(({ key }) =>
      key === "n1" ? Promise.reject(refused(400)) : Promise.resolve("d2"),
    );
    const { queue } = setUp({ saveNote });
    await queue.add(noteAt(1));
    await queue.add(noteAt(2));

    await queue.send(ANNA);
    await queue.send(ANNA);

    expect(queue.current().waiting).toEqual([noteAt(1, { refusal: "Nie da się" })]);
    expect(saveNote).toHaveBeenCalledTimes(2);

    saveNote.mockResolvedValue("d1");
    await queue.retry("n1");
    await queue.send(ANNA);
    expect(queue.current().waiting).toEqual([]);
  });

  it("cudzego zapisu nie pokazuje i nie wysyła", async () => {
    const { queue, calls, store } = setUp();
    await queue.add(noteAt(1, { personId: "jan" }));

    await queue.send(ANNA);

    expect(calls).toEqual([]);
    expect(queue.current().waiting).toEqual([]);
    expect(await store.all()).toHaveLength(1);
  });

  it("nie wysyła, gdy w drugiej karcie zalogował się ktoś inny", async () => {
    const { queue, calls, store } = setUp({ whoAmI: () => Promise.resolve("jan") });
    await queue.add(noteAt(1));

    await queue.send(ANNA);

    expect(calls).toEqual([]);
    expect(await store.all()).toHaveLength(1);
  });

  it("zapis dodany w trakcie wysyłania też idzie", async () => {
    let release = () => {};
    const { queue, calls } = setUp({
      savePhoto: () =>
        new Promise((resolve) => {
          release = resolve;
        }),
    });
    await queue.add(noteAt(1, { photos: [photo("a")] }));
    const first = queue.send(ANNA);
    await vi.waitFor(() => {
      expect(calls).toEqual(["n1", "sent"]);
    });
    // Zwykłe wysyłanie nie jest kłopotem, o którym trzeba mówić.
    expect(queue.current().late.size).toBe(0);

    await queue.add(noteAt(2));
    const second = queue.send(ANNA);
    release();
    await Promise.all([first, second]);

    expect(calls).toEqual(["n1", "sent", "sent", "n2", "sent"]);
    expect(queue.current().waiting).toEqual([]);
  });

  it("usuwa tylko ten zapis, który ktoś wskazał", async () => {
    const { queue } = setUp({ whoAmI: noNetwork });
    await queue.add(noteAt(1));
    await queue.add(noteAt(2));
    await queue.send(ANNA);

    await queue.remove("n1");

    expect(queue.current().waiting.map(({ key }) => key)).toEqual(["n2"]);
  });
});
