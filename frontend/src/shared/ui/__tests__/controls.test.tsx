import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import Link from "next/link";
import { describe, expect, it, vi } from "vitest";

import { Button } from "../Button";
import { ChoiceGroup } from "../ChoiceGroup";
import { Field } from "../Field";
import { Switch } from "../Switch";

describe("przycisk", () => {
  it("nie wysyła formularza, dopóki nikt o to nie poprosi", () => {
    render(<Button>Zapisz notatkę</Button>);

    expect(screen.getByRole("button", { name: "Zapisz notatkę" })).toHaveAttribute(
      "type",
      "button",
    );
  });

  it("w trakcie zapisu zostaje na miejscu, ale nie przyjmuje drugiego kliknięcia", () => {
    const send = vi.fn();
    render(
      <Button busy onClick={send}>
        Wyślij ofertę
      </Button>,
    );

    const button = screen.getByRole("button", { name: "Wyślij ofertę" });
    fireEvent.click(button);

    expect(button).toHaveAttribute("aria-busy", "true");
    expect(send).not.toHaveBeenCalled();
  });

  it("jako link zostaje linkiem", () => {
    render(
      <Button asChild>
        <Link href="/oferty">Pokaż oferty</Link>
      </Button>,
    );

    expect(screen.getByRole("link", { name: "Pokaż oferty" })).toHaveAttribute("href", "/oferty");
  });
});

describe("pole", () => {
  it("ma etykietę i podpowiedź, które czyta czytnik ekranu", () => {
    render(<Field label="E-mail firmowy" hint="Ten z domeną firmy" type="email" />);

    const input = screen.getByRole("textbox", { name: "E-mail firmowy" });
    expect(input).toHaveAccessibleDescription("Ten z domeną firmy");
    expect(input).not.toBeInvalid();
  });

  it("błąd mówi przy polu, co poprawić", () => {
    render(<Field label="Kod z aplikacji" error="Wpisz 6 cyfr." />);

    const input = screen.getByRole("textbox", { name: "Kod z aplikacji" });
    expect(input).toBeInvalid();
    expect(input).toHaveAccessibleDescription("Wpisz 6 cyfr.");
  });
});

describe("przełącznik", () => {
  it("zmienia się po kliknięciu i mówi, czy jest włączony", () => {
    const change = vi.fn();
    render(<Switch label="Powiadomienia" checked={false} onChange={change} />);

    fireEvent.click(screen.getByRole("switch", { name: "Powiadomienia", checked: false }));

    expect(change).toHaveBeenCalledWith(true);
  });
});

function Modes() {
  const [value, setValue] = useState<"light" | "dark">("light");
  const options = [
    { value: "light", label: "Jasny" },
    { value: "dark", label: "Ciemny" },
  ] as const;
  return <ChoiceGroup label="Tryb" options={options} value={value} onChange={setValue} />;
}

describe("wybór z kilku", () => {
  it("jest grupą z jedną zaznaczoną odpowiedzią", () => {
    render(<Modes />);

    fireEvent.click(screen.getByRole("radio", { name: "Ciemny" }));

    expect(screen.getByRole("radiogroup", { name: "Tryb" })).toBeVisible();
    expect(screen.getByRole("radio", { name: "Ciemny" })).toBeChecked();
    expect(screen.getByRole("radio", { name: "Jasny" })).not.toBeChecked();
  });
});
