import { FileText, Phone } from "lucide-react";

import { formatDate, formatMoney, formatTime } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { type Column, DataTable } from "@/shared/ui/DataTable";
import { HeroCard } from "@/shared/ui/HeroCard";
import { ListItem } from "@/shared/ui/ListItem";
import { ProgressBar } from "@/shared/ui/ProgressBar";
import { Stat } from "@/shared/ui/Stat";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import { LONG_AMOUNT, LONG_NAME, offers, type SampleOffer } from "../sample";

const STATES = {
  accepted: <StatusBadge tone="ok">Przyjęta</StatusBadge>,
  waiting: <StatusBadge tone="warn">Czeka na odpowiedź</StatusBadge>,
  expired: <StatusBadge tone="danger">Po terminie</StatusBadge>,
};

const columns: Column<SampleOffer>[] = [
  { key: "number", header: "Numer", isShort: true, cell: (offer) => offer.number },
  { key: "client", header: "Klient", cell: (offer) => offer.client },
  { key: "sentAt", header: "Wysłana", isShort: true, cell: (offer) => formatDate(offer.sentAt) },
  { key: "gross", header: "Brutto", isShort: true, cell: (offer) => formatMoney(offer.gross) },
  { key: "state", header: "Stan", cell: (offer) => STATES[offer.state] },
];

/** Tyle, ile mieści najszersza tabela panelu, razem z czynnościami w wierszu. */
const wideColumns: Column<SampleOffer>[] = [
  { key: "client", header: "Klient", cell: (offer) => offer.client },
  ...columns.filter(({ key }) => key !== "client"),
  { key: "time", header: "Przewidywany czas", isShort: true, cell: () => "1 godz. 20 min" },
  {
    key: "change",
    header: "Zmiana",
    isShort: true,
    cell: () => (
      <span className="flex flex-wrap gap-x-5 as-table:flex-nowrap">
        <Button tone="quiet" size="inRow">
          Nowa stawka
        </Button>
        <Button tone="quiet" size="inRow">
          Popraw
        </Button>
      </span>
    ),
  },
];

export function ContentSection() {
  return (
    <>
      <HeroCard
        eyebrow="Teraz"
        title={`Zadzwoń: ${LONG_NAME}`}
        text={`Oferta na ${formatMoney(LONG_AMOUNT)} czeka od wczoraj, ${formatTime("2026-10-08T07:05:00Z")}.`}
        actions={
          <>
            <Button tone="onColor">
              <Phone aria-hidden className="size-5" />
              Zadzwoń
            </Button>
            <Button tone="onColorQuiet">Przełóż na jutro</Button>
          </>
        }
      />
      <div className="grid gap-5 desktop:grid-cols-2">
        <Card aria-label="Liczby">
          <div className="flex flex-wrap gap-x-10 gap-y-5">
            <Stat value="11" label="U klienta" hint="najstarsza od 9 dni" />
            <Stat value={formatMoney(LONG_AMOUNT)} label="Czeka na decyzję" />
          </div>
          <p className="mt-5 mb-2 text-small text-ink-muted">Zrobione 7 z 11</p>
          <ProgressBar label="Zrobione oferty" value={64} />
        </Card>
        <Card aria-label="Lista">
          <ul>
            <ListItem title={LONG_NAME} detail="Montaż kamer, czwartek" icon={FileText} />
            <ListItem
              title="Pensjonat Pod Lipami"
              detail="Ostatni kontakt wczoraj"
              aside={STATES.waiting}
              href="/podglad"
            />
          </ul>
        </Card>
      </div>
      <Card aria-label="Tabela z przyciskami">
        <DataTable
          isWide
          caption="Oferty z przyciskami"
          columns={wideColumns}
          rows={offers}
          rowKey={(offer) => offer.id}
        />
      </Card>
      <Card aria-label="Tabela">
        <DataTable caption="Oferty" columns={columns} rows={offers} rowKey={(offer) => offer.id} />
      </Card>
    </>
  );
}
