import { clsx } from "clsx";

import Link from "next/link";

import { initialsOf } from "@/features/customers/lib/customers";
import { formatMoney } from "@/shared/format";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { CaseRow } from "../api";
import { caseAddress, dueOf, nameOf } from "../lib/cases";
import { texts } from "../texts";
import { CaseActions } from "./CaseActions";

interface Props {
  row: CaseRow;
  canEdit: boolean;
  isMoving: boolean;
  onMove: (row: CaseRow) => void;
  onDrag: (row: CaseRow | null) => void;
}

export function BoardCard({ row, canEdit, isMoving, onMove, onDrag }: Props) {
  const { tone, text } = dueOf(row);
  const canMove = canEdit && row.state === "OPEN" && row.owner_id !== null && !isMoving;
  return (
    <li
      draggable={canMove}
      onDragStart={(event) => {
        // why: zaznaczony tekst da się ciągnąć zawsze, także z karty, której nie wolno ruszyć.
        if (!canMove || event.target !== event.currentTarget) return;
        // why: bez żadnych danych Firefox nie zaczyna przeciągania.
        event.dataTransfer.setData("text/plain", row.number);
        event.dataTransfer.effectAllowed = "move";
        onDrag(row);
      }}
      onDragEnd={() => {
        onDrag(null);
      }}
      className={clsx(
        "surface-card flex min-w-0 flex-col items-start gap-2 rounded-row p-3.5 wrap-anywhere",
        canMove && "cursor-grab",
      )}
    >
      {/* why: łącze ma własne przeciąganie, które zabrałoby myszy całą kartę. */}
      <Link
        href={caseAddress(row.id)}
        draggable={false}
        className="flex min-h-11 w-full items-center rounded-field font-name"
      >
        {nameOf(row)}
      </Link>
      {row.customer && <p className="text-small text-ink-muted">{row.title}</p>}
      {row.state === "OPEN" && row.next_step && <p className="text-small">{row.next_step}</p>}
      <div className="flex w-full flex-wrap items-center justify-between gap-2">
        <StatusBadge tone={tone}>{text}</StatusBadge>
        {row.estimated_net && (
          <span className="text-label font-name whitespace-nowrap tabular-nums">
            {formatMoney(row.estimated_net)}
          </span>
        )}
      </div>
      <div className="flex w-full items-center justify-between gap-2">
        <Owner name={row.owner_name} />
        {canEdit && <CaseActions row={row} isMoving={isMoving} onMove={onMove} />}
      </div>
    </li>
  );
}

function Owner({ name }: { name: string }) {
  if (!name) return <span className="text-small font-name">{texts.free}</span>;
  return (
    <span title={name}>
      <span
        aria-hidden
        className="flex size-8 items-center justify-center rounded-pill bg-primary text-caption font-bold text-on-primary"
      >
        {initialsOf(name)}
      </span>
      <span className="sr-only">
        {texts.leads} <span>{name}</span>
      </span>
    </span>
  );
}
