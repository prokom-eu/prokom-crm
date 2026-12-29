import { companyToday } from "@/shared/format";
import { Field } from "@/shared/ui/Field";

import type { Service } from "../api";
import { amountToApi, amountToField } from "../lib/priceList";
import { texts } from "../texts";
import type { Mistake, Read } from "./FormDialog";

const { fields } = texts;

export const readRate = (read: Read) => ({
  net: amountToApi(read("net")),
  cost_net: amountToApi(read("cost_net")),
  minutes: Number(read("minutes")),
  valid_from: read("valid_from"),
});

interface Props {
  service?: Service;
  mistake: Mistake;
}

/** Cena, koszt i czas. Zawsze razem, bo opisują jeden dzień cennika. */
export function RateFields({ service, mistake }: Props) {
  const today = companyToday();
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
      <Field
        label={fields.from}
        name="valid_from"
        type="date"
        min={today}
        required
        defaultValue={today}
        error={mistake("valid_from")}
      />
    </>
  );
}
