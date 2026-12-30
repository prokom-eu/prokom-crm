import type { Mistake } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { Field } from "@/shared/ui/Field";

import type { Service } from "../api";
import { amountToApi, amountToField } from "../lib/priceList";
import { texts } from "../texts";

const { fields } = texts;

export const readRate = (read: Read) => ({
  net: amountToApi(read("net")),
  cost_net: amountToApi(read("cost_net")),
  minutes: Number(read("minutes")),
});

interface Props {
  service?: Service;
  mistake: Mistake;
}

/** Cena, koszt i czas. Zawsze razem, bo zmieniają się razem. */
export function RateFields({ service, mistake }: Props) {
  return (
    <>
      <Field
        label={fields.net}
        name="net"
        inputMode="decimal"
        required
        defaultValue={service && amountToField(service.net)}
        error={mistake("net")}
      />
      <Field
        label={fields.cost}
        hint={fields.costHint}
        name="cost_net"
        inputMode="decimal"
        required
        defaultValue={service?.cost_net && amountToField(service.cost_net)}
        error={mistake("cost_net")}
      />
      <Field
        label={fields.minutes}
        name="minutes"
        type="number"
        min={0}
        required
        defaultValue={service?.minutes}
        error={mistake("minutes")}
      />
    </>
  );
}
