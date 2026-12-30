import { useMe } from "@/features/account/hooks/useMe";
import { amountToApi, amountToField } from "@/features/catalog/lib/priceList";
import { choicesOf } from "@/features/customers/lib/customers";
import { CUSTOMERS_VIEW } from "@/features/customers/permissions";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { TextArea } from "@/shared/ui/TextArea";

import { type Case, type CaseSource, changeCase } from "../api";
import { cardTexts } from "../cardTexts";
import { SOURCES, texts } from "../texts";
import { CustomerField } from "./CustomerField";

const { edit } = cardTexts;
const { add } = texts;

export function ChangeCase({ card, isShown }: { card: Case; isShown: boolean }) {
  const { data: me } = useMe();
  const seesCustomers = me?.permissions.includes(CUSTOMERS_VIEW) ?? false;
  return (
    <FormDialog
      title={edit.title}
      submit={edit.submit}
      done={edit.done}
      refreshes={queryKeys.cases}
      item={card}
      trigger={
        isShown && (
          <Button tone="quiet" size="inRow">
            {edit.open}
          </Button>
        )
      }
      save={(read, _key, { row }) =>
        changeCase(row.id, {
          version: row.version,
          case: {
            title: read("title"),
            description: read("description"),
            // Bez nowego wyboru klient zostaje, także ten, którego ta osoba nie widzi.
            ...(read("customer_id") && { customer_id: read("customer_id") }),
            estimated_net: amountToApi(read("estimated_net")) || null,
            source: read("source") as CaseSource,
          },
        })
      }
    >
      {(mistake, { row, description, source, has_hidden_customer }) => (
        <>
          <Field
            label={add.title}
            name="title"
            maxLength={200}
            required
            defaultValue={row.title}
            error={mistake("case.title")}
          />
          {seesCustomers && !has_hidden_customer && (
            <CustomerField start={row.customer} error={mistake("case.customer_id")} />
          )}
          <TextArea
            label={add.need}
            name="description"
            maxLength={5000}
            defaultValue={description}
          />
          <Field
            label={edit.value}
            name="estimated_net"
            inputMode="decimal"
            defaultValue={amountToField(row.estimated_net ?? "")}
            error={mistake("case.estimated_net")}
          />
          <ChoiceField
            label={add.source}
            name="source"
            options={choicesOf(SOURCES)}
            start={source}
          />
        </>
      )}
    </FormDialog>
  );
}
