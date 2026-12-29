import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { companyToday } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { type Consent, giveConsent, type Person } from "../api";
import { cardTexts, CONSENT_SOURCES, PURPOSES } from "../cardTexts";
import { channelsOf, givenFor, momentOf } from "../lib/consents";
import { choicesOf, personName } from "../lib/customers";

const { consents, people } = cardTexts;
const { add } = consents;
const SOURCES = choicesOf(CONSENT_SOURCES).filter(({ value }) => value !== "PORTAL");

export function GiveConsent({ person }: { person: Person }) {
  const channels = channelsOf(person);
  return (
    <FormDialog
      title={add.title}
      text={add.text}
      submit={add.submit}
      done={add.done}
      refreshes={queryKeys.customers}
      item={person}
      trigger={
        <Button
          tone="quiet"
          size="inRow"
          aria-label={`${add.open}: ${personName(person) || people.nameless}`}
        >
          {add.open}
        </Button>
      }
      save={(read, key, opened) => {
        const channel = read("channel") as Consent["channel"];
        return giveConsent(
          opened.id,
          {
            channel,
            purpose: read("purpose") as Consent["purpose"],
            source: read("source") as Consent["source"],
            text_version: read("text_version"),
            given_at: momentOf(read("day"), companyToday()),
            given_for: givenFor(opened, channel),
          },
          key,
        );
      }}
    >
      {(mistake) => (
        <>
          <ChoiceField
            label={consents.channel}
            name="channel"
            options={channels}
            start={channels[0]?.value ?? "PHONE"}
          />
          <ChoiceField
            label={consents.purpose}
            name="purpose"
            options={choicesOf(PURPOSES)}
            start="REMINDERS"
          />
          <ChoiceField label={consents.source} name="source" options={SOURCES} start="IN_PERSON" />
          <Field
            label={consents.version}
            hint={consents.versionHint}
            name="text_version"
            maxLength={40}
            required
            error={mistake("text_version")}
          />
          <Field
            label={consents.day}
            name="day"
            type="date"
            required
            max={companyToday()}
            defaultValue={companyToday()}
            error={mistake("given_at")}
          />
        </>
      )}
    </FormDialog>
  );
}
