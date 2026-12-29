import { formatMoney } from "@/shared/format";
import { LINES } from "@/shared/lines";
import { type Column, DataTable } from "@/shared/ui/DataTable";

import type { Service } from "../api";
import { formatMinutes, type LineChoice } from "../lib/priceList";
import { texts } from "../texts";
import { ChangeService, NewRate } from "./ServiceForms";

const { columns, priceList } = texts;

const NAME: Column<Service> = {
  key: "name",
  header: columns.service,
  cell: ({ name, description }) => (
    <>
      <span className="font-name">{name}</span>
      {description && <span className="block text-small text-ink-muted">{description}</span>}
    </>
  ),
};
const UNIT: Column<Service> = {
  key: "unit",
  header: columns.unit,
  isShort: true,
  cell: ({ unit }) => unit,
};
const COST: Column<Service> = {
  key: "cost",
  header: columns.cost,
  isShort: true,
  cell: ({ cost_net }) => cost_net && formatMoney(cost_net),
};
const MINUTES: Column<Service> = {
  key: "minutes",
  header: columns.minutes,
  isShort: true,
  cell: ({ minutes }) => formatMinutes(minutes),
};
const LINE: Column<Service> = {
  key: "line",
  header: columns.line,
  isShort: true,
  cell: ({ line }) => (
    <span className="inline-block rounded-pill bg-neutral px-2.5 py-0.5 text-small font-name">
      {line ? LINES[line] : priceList.forEveryLine}
    </span>
  ),
};
const change = (onLine: (line: LineChoice) => void): Column<Service> => ({
  key: "change",
  header: columns.change,
  isShort: true,
  cell: (service) => (
    <span className="flex flex-wrap gap-x-5 as-table:flex-nowrap">
      <NewRate service={service} />
      <ChangeService service={service} onLine={onLine} />
    </span>
  ),
});

/** Gdy przykładowe są tylko niektóre stawki, wiersz mówi, które. */
const net = (marksExamples: boolean): Column<Service> => ({
  key: "net",
  header: columns.net,
  isShort: true,
  cell: (service) => (
    <>
      <span className="font-name">{formatMoney(service.net)}</span>
      {marksExamples && service.is_example && (
        <span className="block text-small text-ink-muted">{priceList.example}</span>
      )}
    </>
  ),
});

interface Props {
  services: Service[];
  marksExamples: boolean;
  showsCost: boolean;
  /** Bez tego nie ma przycisków zmiany. */
  onLine: ((line: LineChoice) => void) | undefined;
}

export function ServicesTable({ services, marksExamples, showsCost, onLine }: Props) {
  const shown = [
    NAME,
    UNIT,
    net(marksExamples),
    ...(showsCost ? [COST] : []),
    MINUTES,
    LINE,
    ...(onLine ? [change(onLine)] : []),
  ];
  return (
    <DataTable
      isWide
      caption={priceList.title}
      columns={shown}
      rows={services}
      rowKey={(service) => service.id}
    />
  );
}
