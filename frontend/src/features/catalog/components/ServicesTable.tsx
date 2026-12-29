import { formatMoney } from "@/shared/format";
import { type Column, DataTable } from "@/shared/ui/DataTable";

import type { Service } from "../api";
import { formatMinutes, LINES } from "../lib/priceList";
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
const UNIT: Column<Service> = { key: "unit", header: columns.unit, cell: ({ unit }) => unit };
const COST: Column<Service> = {
  key: "cost",
  header: columns.cost,
  isNumber: true,
  cell: ({ cost_net }) => cost_net && formatMoney(cost_net),
};
const MINUTES: Column<Service> = {
  key: "minutes",
  header: columns.minutes,
  isNumber: true,
  cell: ({ minutes }) => formatMinutes(minutes),
};
const LINE: Column<Service> = {
  key: "line",
  header: columns.line,
  cell: ({ line }) => (
    <span className="inline-block whitespace-nowrap rounded-pill bg-neutral px-2.5 py-0.5 text-small font-name">
      {line ? LINES[line] : priceList.forEveryLine}
    </span>
  ),
};
const CHANGE: Column<Service> = {
  key: "change",
  header: columns.change,
  cell: (service) => (
    <span className="flex gap-x-5 whitespace-nowrap">
      <NewRate service={service} />
      <ChangeService service={service} />
    </span>
  ),
};

/** Gdy przykładowe są tylko niektóre stawki, wiersz mówi, które. */
const net = (marksExamples: boolean): Column<Service> => ({
  key: "net",
  header: columns.net,
  isNumber: true,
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
  canChange: boolean;
}

export function ServicesTable({ services, marksExamples, showsCost, canChange }: Props) {
  const shown = [
    NAME,
    UNIT,
    net(marksExamples),
    ...(showsCost ? [COST] : []),
    MINUTES,
    LINE,
    ...(canChange ? [CHANGE] : []),
  ];
  return (
    <DataTable
      caption={priceList.title}
      columns={shown}
      rows={services}
      rowKey={(service) => service.id}
    />
  );
}
