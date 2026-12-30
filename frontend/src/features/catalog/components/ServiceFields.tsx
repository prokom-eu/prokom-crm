import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { Field } from "@/shared/ui/Field";

import type { Service } from "../api";
import { EVERY_LINE, lineChoices } from "../lib/priceList";
import { texts } from "../texts";

const { fields } = texts;

export const readService = (read: Read) => ({
  name: read("name"),
  description: read("description"),
  unit: read("unit"),
  line: (read("line") || null) as Service["line"],
});

export function ServiceFields({ service, mistake }: { service?: Service; mistake: Mistake }) {
  return (
    <>
      <Field
        label={fields.name}
        name="name"
        maxLength={200}
        required
        defaultValue={service?.name}
        error={mistake("service.name")}
      />
      <Field
        label={fields.description}
        name="description"
        maxLength={300}
        defaultValue={service?.description}
        error={mistake("service.description")}
      />
      <Field
        label={fields.unit}
        hint={fields.unitHint}
        name="unit"
        maxLength={20}
        required
        defaultValue={service?.unit}
        error={mistake("service.unit")}
      />
      <ChoiceField
        label={fields.line}
        name="line"
        options={lineChoices(texts.priceList.everyLine)}
        start={service?.line ?? EVERY_LINE}
      />
    </>
  );
}
