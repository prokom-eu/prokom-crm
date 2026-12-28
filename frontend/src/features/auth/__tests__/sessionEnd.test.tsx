import { useMutation, useQuery } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import { ApiProblem } from "@/shared/api/problem";
import { leaveTo } from "@/shared/navigation";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const refusal = (status: number) => () => Promise.reject(new ApiProblem(status, {}));

function Screen({ ask, change }: { ask: () => Promise<string>; change: () => Promise<string> }) {
  const { failureCount } = useQuery({ queryKey: ["klienci"], queryFn: ask });
  const { mutate } = useMutation({ mutationFn: change });
  return (
    <button
      onClick={() => {
        mutate();
      }}
    >
      Zapisz, prób: {failureCount}
    </button>
  );
}

const open = (ask: () => Promise<string>, change: () => Promise<string>) => {
  render(
    <Providers>
      <Screen ask={ask} change={change} />
    </Providers>,
  );
};
const fine = () => Promise.resolve("dane");

describe("koniec sesji w trakcie pracy", () => {
  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
    window.history.replaceState(null, "", "/wyglad");
  });

  // why: pełne wczytanie strony czyści dane poprzedniej osoby z pamięci przeglądarki.
  it("odmowa przy czytaniu prowadzi do logowania z powrotem w to samo miejsce", async () => {
    const ask = vi.fn(refusal(401));
    open(ask, fine);

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/logowanie?powrot=%2Fwyglad&powod=koniec-sesji");
    });
    expect(ask).toHaveBeenCalledTimes(1);
  });

  it("odmowa przy zapisie też", async () => {
    open(fine, refusal(401));

    fireEvent.click(screen.getByRole("button"));

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledTimes(1);
    });
  });

  it.each([403, 404, 500])("odmowa %s nikogo nie wylogowuje", async (status) => {
    const change = vi.fn(refusal(status));
    open(fine, change);

    fireEvent.click(screen.getByRole("button"));

    await waitFor(() => {
      expect(change).toHaveBeenCalled();
    });
    expect(leaveTo).not.toHaveBeenCalled();
  });

  it("na ekranie logowania nie wchodzi w kółko", async () => {
    window.history.replaceState(null, "", "/logowanie?powrot=%2Fwyglad");
    const ask = vi.fn(refusal(401));
    open(ask, fine);

    await waitFor(() => {
      expect(ask).toHaveBeenCalled();
    });
    expect(leaveTo).not.toHaveBeenCalled();
  });
});
