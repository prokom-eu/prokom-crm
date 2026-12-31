import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import { LogOut } from "@/features/account/components/LogOut";
import { fakeApi, refuse } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

import { CaptureProvider } from "../components/CaptureProvider";
import { DraftsScreen } from "../components/DraftsScreen";
import { device } from "./fakeStore";
import {
  goOffline,
  noNetwork,
  openCapture,
  Opener,
  openPanel,
  SAVE,
  save,
  WITH_CAPTURE,
  write,
} from "./openCapture";

vi.mock("../storage", () => import("./fakeStore"));
vi.mock("next/navigation", () => ({
  usePathname: () => "/sprawy",
  useSearchParams: () => new URLSearchParams(),
  useRouter: () => ({ push: vi.fn() }),
}));

const TEXT = "Kto i czego potrzebuje";
const waitsNote = () => screen.queryByText(/czekają na wysłanie/);

beforeEach(() => {
  device.lasts = true;
});

describe("bez zasięgu", () => {
  it("wysyłanie w tle razem z odświeżeniem listy nie przedłuża sesji", async () => {
    const api = fakeApi({
      "GET menu": WITH_CAPTURE,
      "GET auth/me": [ME, noNetwork, ME, ME, ME],
      [SAVE]: { id: "d1" },
      "GET drafts": { drafts: [], has_more: false },
    });
    render(
      <Providers>
        <CaptureProvider>
          <Opener />
          <DraftsScreen />
        </CaptureProvider>
      </Providers>,
    );
    fireEvent.click(await screen.findByRole("button", { name: "Szybki zapis" }));
    const comeBack = goOffline();
    write(TEXT, "Kamery");
    save();
    await screen.findByText("Kamery");
    const before = api.sent.length;

    comeBack();

    await waitFor(() => {
      expect(screen.queryByText("Kamery")).not.toBeInTheDocument();
    });
    await waitFor(() => {
      expect(api.queries("GET drafts")).toHaveLength(2);
    });
    const after = api.sent.slice(before).filter(({ isInBackground }) => !isInBackground);
    expect(after).toEqual([]);
  });

  it("zapis czeka, mówi o tym i po powrocie sieci wysyła się sam, raz", async () => {
    const api = openPanel({
      "GET auth/me": [ME, noNetwork, ME, ME, ME],
      [SAVE]: [{ id: "d1" }],
    });
    await openCapture();
    const comeBack = goOffline();
    write("Numer telefonu", "600 000 000");
    save();

    expect(await screen.findByText(/Nie ma internetu.*Szybki zapis działa/)).toBeVisible();
    expect(await screen.findByText("Zapisy, które czekają na wysłanie: 1")).toBeVisible();
    // Bez sieci link zabrałby panel, bo przeglądarka nie otworzy następnej strony.
    expect(screen.queryByRole("link", { name: "Zobacz" })).not.toBeInTheDocument();
    expect(api.bodies(SAVE)).toEqual([]);

    comeBack();

    await waitFor(() => {
      expect(waitsNote()).not.toBeInTheDocument();
    });
    expect(api.bodies(SAVE)).toEqual([expect.objectContaining({ phone: "600 000 000" })]);
  });

  it("gdy serwer nie odpowiada, mówi o tym i prowadzi do listy", async () => {
    openPanel({ [SAVE]: refuse(503, "unavailable") });
    await openCapture();
    write(TEXT, "Kamery");
    save();

    expect(await screen.findByText("Zapisy, które czekają na wysłanie: 1")).toBeVisible();
    expect(screen.getByRole("link", { name: "Zobacz" })).toHaveAttribute("href", "/szybko");
  });

  it("gdy przeglądarka nic nie zachowa, prosi, żeby nie zamykać strony, także z siecią", async () => {
    device.lasts = false;
    openPanel({ [SAVE]: refuse(503, "unavailable") });
    await openCapture();
    write(TEXT, "Kamery");
    save();

    expect(await screen.findByText(/^Zapisane, ale nie zamykaj tej strony/)).toBeVisible();
    expect(await screen.findByText(/czekają.*Nie zamykaj tej strony/)).toBeVisible();
  });

  it("po końcu sesji mówi, że trzeba się zalogować", async () => {
    openPanel({ "GET auth/me": [ME, refuse(401, "not_authenticated")] });
    await openCapture();
    write(TEXT, "Kamery");
    save();

    expect(await screen.findByText(/Zaloguj się jeszcze raz/)).toBeVisible();
    expect(screen.getByRole("link", { name: "Zaloguj się" })).toHaveAttribute(
      "href",
      "/logowanie?powrot=%2Fsprawy&powod=koniec-sesji",
    );
  });

  it("przed wylogowaniem mówi, co zostanie na tym urządzeniu", async () => {
    fakeApi({
      "GET menu": WITH_CAPTURE,
      "GET auth/me": ME,
      [SAVE]: refuse(503, "unavailable"),
    });
    render(
      <Providers>
        <CaptureProvider>
          <Opener />
          <LogOut />
        </CaptureProvider>
      </Providers>,
    );
    fireEvent.click(await screen.findByRole("button", { name: "Szybki zapis" }));
    write(TEXT, "Kamery");
    save();

    expect(await screen.findByText(/Po wylogowaniu zostaną na tym urządzeniu/)).toBeVisible();
  });
});
