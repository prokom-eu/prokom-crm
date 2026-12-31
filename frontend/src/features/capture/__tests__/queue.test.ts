import { describe, expect, it, vi } from "vitest";

import { ApiProblem } from "@/shared/api/problem";

import { createQueue, type Server } from "../lib/queue";
import { memoryStore, type Waiting } from "../lib/waiting";

const ANNA = "anna";
const photo = (key: string) => ({ key, name: `${key}.jpg`, content: new Blob([key]) });
const noteAt = (minute: number, more: Partial<Waiting> = {}): Waiting => ({
  key: `n${String(minute)}`,
  personId: ANNA,
  note: {
    text: `Zapis ${String(minute)}`,
    phone: "",
    waits_today: false,
    captured_at: `2026-12-31T08:0${String(minute)}:00.000Z`,
  },
  photos: [],
  ...more,
});

function setUp(server: Partial<Server> = {}) {
  const store = memoryStore();
  const calls: string[] = [];
  const queue = createQueue({
    store,
    server: {
      whoAmI: () => Promise.resolve(ANNA),
      saveNote: ({ key }) => {
        calls.push(key);
        return Promise.resolve(`draft-${key}`);
      },
      savePhoto: (draftId, { key }) => {
        calls.push(`${draftId}/${key}`);
        return Promise.resolve();
      },
      ...server,
    },
    explain: ({ message }) => message,
    onSent: () => {
      calls.push("sent");
    },
  });
  return { queue, store, calls };
}

const noNetwork = () => Promise.reject(new TypeError("Failed to fetch"));
const refused = (status: number, title = "Nie da się") => new ApiProblem(status, { title });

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
    const [[first], [second]] = saveNote.mock.calls as [[Waiting], [Waiting]];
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

    expect(calls).toEqual(["n1", "sent"]);
    expect(savePhoto.mock.calls.map(([draft, { key }]) => [draft, key])).toEqual([
      ["draft-n1", "a"],
      ["draft-n1", "b"],
      ["draft-n1", "b"],
    ]);
    expect(queue.current().waiting).toEqual([]);
  });

  it.each([500, 503, 429, 408, 401])("po odpowiedzi %i czeka na następną próbę", async (status) => {
    const { queue } = setUp({ saveNote: () => Promise.reject(refused(status)) });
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
      expect(calls).toEqual(["n1"]);
    });
    expect(queue.current().isSending).toBe(true);

    await queue.add(noteAt(2));
    const second = queue.send(ANNA);
    release();
    await Promise.all([first, second]);

    expect(calls).toEqual(["n1", "sent", "n2", "sent"]);
    expect(queue.current()).toEqual({ waiting: [], isSending: false });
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
