import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import PreviewPage from "../podglad/page";

vi.mock("next/server", () => ({ connection: () => Promise.resolve() }));

describe("strona z komponentami", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("nie istnieje, dopóki ktoś jej wprost nie włączy", async () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("UI_PREVIEW", undefined);

    await expect(PreviewPage()).rejects.toThrow("NEXT_HTTP_ERROR_FALLBACK;404");
  });

  it("pokazuje komponenty w testach i zrzutach", async () => {
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("UI_PREVIEW", "1");

    render(await PreviewPage());

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Komponenty");
  });
});
