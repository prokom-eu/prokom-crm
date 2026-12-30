import Link from "next/link";

import { formatMoney } from "@/shared/format";
import { LINES } from "@/shared/lines";
import { type Column, DataTable } from "@/shared/ui/DataTable";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { CaseRow, Process } from "../api";
import { caseAddress, dueOf } from "../lib/cases";
import { texts } from "../texts";
import { CaseActions } from "./CaseActions";

const { columns } = texts;

interface Props {
  rows: CaseRow[];
  processes: Process[];
  canEdit: boolean;
  isMoving: (row: CaseRow) => boolean;
  onMove: (row: CaseRow) => void;
}

export function CasesTable({ rows, processes, canEdit, isMoving, onMove }: Props) {
  const stages = new Map(
    processes.flatMap((process) => process.stages.map(({ id, name }) => [id, name] as const)),
  );
  const shown: Column<CaseRow>[] = [
    {
      key: "title",
      header: columns.title,
      cell: ({ id, title, number, line }) => (
        <>
          <Link
            href={caseAddress(id)}
            className="flex min-h-11 items-center rounded-field font-name text-primary-text"
          >
            {title}
          </Link>
          <span className="block text-small text-ink-muted">
            <span className="whitespace-nowrap">{number}</span>, {LINES[line]}
          </span>
        </>
      ),
    },
    { key: "customer", header: columns.customer, cell: ({ customer }) => customer?.name },
    { key: "stage", header: columns.stage, cell: ({ stage_id }) => stages.get(stage_id) },
    {
      key: "owner",
      header: columns.owner,
      cell: ({ owner_name }) => owner_name || texts.free,
    },
    {
      key: "nextStep",
      header: columns.nextStep,
      cell: (row) => {
        const { tone, text } = dueOf(row);
        return (
          <span className="flex flex-col items-start gap-1">
            {row.state === "OPEN" && row.next_step && <span>{row.next_step}</span>}
            <StatusBadge tone={tone}>{text}</StatusBadge>
          </span>
        );
      },
    },
    {
      key: "value",
      header: columns.value,
      isShort: true,
      cell: ({ estimated_net }) => estimated_net && formatMoney(estimated_net),
    },
  ];
  if (canEdit)
    shown.push({
      key: "actions",
      header: columns.actions,
      isShort: true,
      cell: (row) => <CaseActions row={row} isMoving={isMoving(row)} onMove={onMove} />,
    });
  return (
    <DataTable caption={texts.title} columns={shown} rows={rows} rowKey={({ id }) => id} isWide />
  );
}
