import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Button } from "../Button";
import { Dialog } from "../Dialog";
import { ToastProvider, useToast } from "../Toast";

describe("okno", () => {
  it("otwiera się z tytułem, a Escape oddaje fokus przyciskowi", async () => {
    render(
      <Dialog
        trigger={<Button>Zmień hasło</Button>}
        title="Nowe hasło"
        text="Co najmniej 12 znaków."
      >
        <Button>Zapisz hasło</Button>
      </Dialog>,
    );
    const trigger = screen.getByRole("button", { name: "Zmień hasło" });
    trigger.focus();
    fireEvent.click(trigger);

    const dialog = await screen.findByRole("dialog", { name: "Nowe hasło" });
    expect(dialog).toHaveAccessibleDescription("Co najmniej 12 znaków.");
    fireEvent.keyDown(dialog, { key: "Escape" });

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(trigger).toHaveFocus();
  });
});

function Closing({ undo }: { undo: () => void }) {
  const { show } = useToast();
  return (
    <Button
      onClick={() => {
        show("Sprawa zamknięta", { undo });
      }}
    >
      Zamknij sprawę
    </Button>
  );
}

describe("powiadomienie z „Cofnij”", () => {
  it("cofa czynność raz i znika", async () => {
    const undo = vi.fn();
    render(
      <ToastProvider>
        <Closing undo={undo} />
      </ToastProvider>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Zamknij sprawę" }));

    fireEvent.click(await screen.findByRole("button", { name: "Cofnij" }));

    expect(undo).toHaveBeenCalledOnce();
    await waitFor(() => {
      expect(screen.queryByRole("button", { name: "Cofnij" })).not.toBeInTheDocument();
    });
  });

  it("nowe powiadomienie zastępuje stare, więc „Cofnij” dotyczy ostatniej czynności", () => {
    const undo = vi.fn();
    render(
      <ToastProvider>
        <Closing undo={undo} />
      </ToastProvider>,
    );
    const button = screen.getByRole("button", { name: "Zamknij sprawę" });

    act(() => {
      button.click();
    });
    act(() => {
      button.click();
    });

    expect(screen.getAllByRole("button", { name: "Cofnij" })).toHaveLength(1);
  });
});
