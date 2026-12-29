import { useState } from "react";

import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Field } from "@/shared/ui/Field";

import type { Service } from "../api";
import { EVERY_LINE, type LineChoice, lineChoices } from "../lib/priceList";
import { texts } from "../texts";
import type { Mistake, Read } from "./FormDialog";

const { fields } = texts;

export const readService = (read: Read) => ({
  name: read("name"),
  description: read("description"),
  unit: read("unit"),
  line: (read("line") || null) as Service["line"],
});

export function ServiceFields({ service, mistake }: { service?: Service; mistake: Mistake }) {
  const [line, setLine] = useState<LineChoice>(service?.line ?? EVERY_LINE);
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
      <div className="flex flex-col gap-1.5">
        <span className="text-label font-name">{fields.line}</span>
        <ChoiceGroup
          label={fields.line}
          options={lineChoices(texts.priceList.everyLine)}
          value={line}
          onChange={setLine}
        />
        <input type="hidden" name="line" value={line} />
      </div>
    </>
  );
}
