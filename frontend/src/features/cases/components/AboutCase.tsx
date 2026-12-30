import Link from "next/link";

import { Facts } from "@/features/customers/components/Facts";
import { customerAddress } from "@/features/customers/lib/customers";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatMoney, formatWhen } from "@/shared/format";
import { LINES } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

import { type Case, giveCase } from "../api";
import { cardTexts } from "../cardTexts";
import { SOURCES, texts } from "../texts";
import { ChangeCase } from "./ChangeCase";
import { PersonField } from "./PersonField";

const { about, give } = cardTexts;

export function AboutCase({ card, canEdit }: { card: Case; canEdit: boolean }) {
  const { row } = card;
  const isOpen = row.state === "OPEN";
  return (
    <Card>
      <h2 className="text-heading font-bold">{about.title}</h2>
      <Facts
        facts={[
          { name: about.customer, value: customerOf(card) },
          { name: about.owner, value: row.owner_name || texts.free },
          { name: texts.filters.line, value: LINES[row.line] },
          { name: about.source, value: SOURCES[card.source] },
          { name: about.value, value: row.estimated_net && formatMoney(row.estimated_net) },
          row.answered_at
            ? { name: about.answered, value: formatWhen(row.answered_at) }
            : { name: about.promised, value: formatWhen(row.answer_by) },
        ]}
      />
      {canEdit && (
        <div className="mt-3 flex flex-wrap gap-x-5">
          <ChangeCase card={card} isShown={isOpen} />
          <GiveCase card={card} isShown={isOpen && row.owner_id !== null && card.may_give} />
        </div>
      )}
    </Card>
  );
}

function customerOf({ row: { customer }, has_hidden_customer }: Case) {
  if (!customer) return has_hidden_customer && about.hidden;
  return (
    <Link href={customerAddress(customer.id)} className="text-primary-text underline">
      {customer.name}
    </Link>
  );
}

function GiveCase({ card: { row }, isShown }: { card: Case; isShown: boolean }) {
  return (
    <FormDialog
      title={give.title}
      text={give.text}
      submit={give.submit}
      done={give.done}
      refreshes={queryKeys.cases}
      item={row}
      trigger={
        isShown && (
          <Button tone="quiet" size="inRow">
            {give.open}
          </Button>
        )
      }
      save={(read, _key, { id }) => giveCase(id, read("owner_id"))}
    >
      {(mistake, opened) => (
        <PersonField
          label={give.owner}
          name="owner_id"
          line={opened.line}
          start={opened.owner_id ?? ""}
          error={mistake("owner_id")}
        />
      )}
    </FormDialog>
  );
}
