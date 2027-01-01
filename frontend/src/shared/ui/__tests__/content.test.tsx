import { render, screen, within } from "@testing-library/react";
import { Users } from "lucide-react";
import { describe, expect, it } from "vitest";

import { Button } from "../Button";
import { DataTable } from "../DataTable";
import { ListItem } from "../ListItem";
import { Logo } from "../Logo";
import { ProgressBar } from "../ProgressBar";
import { Skeleton } from "../Skeleton";
import { StateMessage } from "../StateMessage";
import { Stat } from "../Stat";
import { StatusBadge } from "../StatusBadge";

describe("tabela", () => {
  it("łączy każdą komórkę z nazwą kolumny, także gdy na telefonie nie ma nagłówka", () => {
    const columns = [
      { key: "customer", header: "Klient", cell: (row: { name: string }) => row.name },
      { key: "value", header: "Wartość", cell: () => "8 420,00 zł" },
    ];
    render(
      <DataTable
        caption="Oferty"
        columns={columns}
        rows={[{ name: "Karczma Watra" }]}
        rowKey={(row) => row.name}
      />,
    );

    const table = screen.getByRole("table", { name: "Oferty" });
    expect(within(table).getAllByRole("columnheader")).toHaveLength(2);
    expect(within(table).getByRole("cell", { name: /Karczma Watra/ })).toHaveTextContent(
      "KlientKarczma Watra",
    );
  });
});

describe("tabela z komórką, która nie dotyczy wiersza", () => {
  it("chowa ją razem z nazwą, a następne zostają w swoich kolumnach", () => {
    const columns = [
      { key: "name", header: "Nazwa", cell: () => "Uwaga" },
      { key: "value", header: "Wartość", cell: () => null },
      { key: "day", header: "Dzień", cell: () => "dziś" },
    ];
    render(<DataTable caption="Pozycje" columns={columns} rows={[1]} rowKey={String} />);

    const [, value, day] = screen.getAllByRole("cell");
    expect(value).toHaveClass("hidden");
    expect(day).not.toHaveClass("hidden");
    expect(day).toHaveAttribute("aria-colindex", "3");
  });
});

describe("stany i liczby", () => {
  it("stan pusty mówi, czego brakuje i od czego zacząć", () => {
    render(
      <StateMessage
        icon={Users}
        title="Nie masz jeszcze klientów"
        text="Dodaj pierwszego."
        actions={<Button>Dodaj klienta</Button>}
      />,
    );

    expect(screen.getByRole("heading", { name: "Nie masz jeszcze klientów" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Dodaj klienta" })).toBeVisible();
  });

  it("znacznik stanu ma słowo i ikonę, nie sam kolor", () => {
    const { container } = render(<StatusBadge tone="warn">Do wzięcia</StatusBadge>);

    expect(screen.getByText("Do wzięcia")).toBeVisible();
    expect(container.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
  });

  it("pasek postępu podaje wartość i nie wychodzi poza zakres", () => {
    render(<ProgressBar label="Cel miesiąca" value={130} />);

    expect(screen.getByRole("progressbar", { name: "Cel miesiąca" })).toHaveAttribute(
      "aria-valuenow",
      "100",
    );
  });

  it("liczba stoi razem ze swoim podpisem", () => {
    render(<Stat value="11" label="U klienta" hint="czekamy na odpowiedź" />);

    expect(screen.getByRole("term")).toHaveTextContent("U klienta");
    expect(screen.getAllByRole("definition")[0]).toHaveTextContent("11");
  });

  it("szkielet mówi raz, że trwa ładowanie", () => {
    render(<Skeleton label="Wczytuję oferty" lines={3} />);

    expect(screen.getByRole("status")).toHaveTextContent("Wczytuję oferty");
  });

  it("pozycja listy prowadzi do swojego ekranu", () => {
    render(
      <ul>
        <ListItem title="Hotel Halny" detail="oferta wygasa w czwartek" href="/oferty" />
      </ul>,
    );

    expect(screen.getByRole("link", { name: /Hotel Halny/ })).toHaveAttribute("href", "/oferty");
  });

  it("logo ma nazwę firmy", () => {
    render(<Logo />);

    expect(screen.getByRole("img", { name: "PRO-KOM" })).toBeVisible();
  });
});
