import { useState } from "react";

import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import { ManyField } from "@/features/forms/components/ManyField";
import { Field } from "@/shared/ui/Field";

import type { CardData, Owner } from "../api";
import { KIND_CHOICES, LINE_CHOICES, SOURCE_CHOICES } from "../lib/customers";
import { texts } from "../texts";
import { Step } from "./Step";

const { add, fields } = texts;

export function WhoStep({ mistake }: { mistake: Mistake }) {
  const [kind, setKind] = useState<CardData["kind"]>("COMPANY");
  return (
    <Step number={1} title={add.who} text={add.whoText}>
      <ChoiceField
        label={fields.kind}
        name="kind"
        options={KIND_CHOICES}
        start={kind}
        onChange={setKind}
      />
      {kind !== "PERSON" && (
        <Field
          label={fields.nip}
          name="nip"
          inputMode="numeric"
          maxLength={40}
          error={mistake("card.nip")}
        />
      )}
      <Field
        label={kind === "PERSON" ? fields.personName : fields.name}
        name="name"
        maxLength={300}
        required
        error={mistake("card.name")}
      />
    </Step>
  );
}

export function PersonStep({ mistake }: { mistake: Mistake }) {
  return (
    <Step number={2} title={add.person} text={add.personText}>
      <div className="grid gap-4 tablet:grid-cols-2">
        <Field label={fields.firstName} name="first_name" maxLength={100} />
        <Field label={fields.lastName} name="last_name" maxLength={100} />
        <Field
          label={fields.phone}
          name="phone"
          type="tel"
          maxLength={40}
          error={mistake("person.phone")}
        />
        <Field
          label={fields.email}
          name="email"
          type="email"
          maxLength={254}
          error={mistake("person.email")}
        />
      </div>
    </Step>
  );
}

interface CareProps {
  owners: Owner[];
  me: string;
  mistake: Mistake;
}

export function CareStep({ owners, me, mistake }: CareProps) {
  const start = owners.find(({ id }) => id === me) ?? owners[0];
  return (
    <Step number={3} title={add.care} text={add.careText}>
      <ChoiceField
        label={fields.owner}
        name="owner_id"
        options={owners.map(({ id, name }) => ({ value: id, label: name }))}
        start={start?.id ?? ""}
      />
      <ManyField
        label={fields.lines}
        name="lines"
        options={LINE_CHOICES}
        // Z jedną linią nie ma czego wybierać.
        start={start?.lines.length === 1 ? start.lines : []}
        error={mistake("card.lines")}
      />
      <ChoiceField label={fields.source} name="source" options={SOURCE_CHOICES} start={"UNKNOWN"} />
    </Step>
  );
}
