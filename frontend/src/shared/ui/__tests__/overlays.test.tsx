import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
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

function OpenedFromList() {
  const [isOpen, setIsOpen] = useState(false);
  return (
    <>
      <button
        onClick={() => {
          setIsOpen(true);
        }}
      >
        Oferta 142
      </button>
      <Dialog title="Oferta 142" open={isOpen} onOpenChange={setIsOpen}>
        <p>Szczegóły</p>
      </Dialog>
    </>
  );
}

it("okno otwarte bez własnego przycisku też oddaje fokus temu, co je otworzyło", async () => {
  render(<OpenedFromList />);
  const row = screen.getByRole("button", { name: "Oferta 142" });
  row.focus();
  fireEvent.click(row);

  fireEvent.keyDown(await screen.findByRole("dialog"), { key: "Escape" });

  await waitFor(() => {
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
  expect(row).toHaveFocus();
});

function Closing({ name = "sprawę", undo }: { name?: string; undo: () => void }) {
  const { show } = useToast();
  return (
    <Button
      onClick={() => {
        show("Sprawa zamknięta", { undo });
      }}
    >
      Zamknij {name}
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
    const [undoFirst, undoLast] = [vi.fn(), vi.fn()];
    render(
      <ToastProvider>
        <Closing name="pierwszą" undo={undoFirst} />
        <Closing name="ostatnią" undo={undoLast} />
      </ToastProvider>,
    );

    for (const name of ["Zamknij pierwszą", "Zamknij ostatnią", "Cofnij"])
      act(() => {
        screen.getByRole("button", { name }).click();
      });

    expect(undoFirst).not.toHaveBeenCalled();
    expect(undoLast).toHaveBeenCalledOnce();
  });

  it("obszar powiadomień przedstawia się po polsku", () => {
    render(<ToastProvider>Treść</ToastProvider>);

    expect(screen.getByRole("region", { name: "Powiadomienia (F8)" })).toBeInTheDocument();
  });
});
