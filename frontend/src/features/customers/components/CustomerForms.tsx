import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { ManyField } from "@/features/forms/components/ManyField";
import { readMany } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { Skeleton } from "@/shared/ui/Skeleton";
import { TextArea } from "@/shared/ui/TextArea";

import { archiveCustomer, type CardData, changeCustomer, changeOwner, type Customer } from "../api";
import { cardTexts } from "../cardTexts";
import { useOwners } from "../hooks/useOwners";
import { KIND_CHOICES, LINE_CHOICES, SOURCE_CHOICES } from "../lib/customers";
import { SOURCES, texts } from "../texts";

const { edit, owners, archive } = cardTexts;
const { fields } = texts;
const LINES_OF_TEXT = [
  { name: "short_name", label: fields.shortName, maxLength: 100 },
  { name: "nip", label: fields.nip, maxLength: 40, inputMode: "numeric" },
  { name: "regon", label: fields.regon, maxLength: 40, inputMode: "numeric" },
] as const;

const link = (text: string) => (
  <Button tone="quiet" size="inRow">
    {text}
  </Button>
);

export function ChangeCustomer({ customer }: { customer: Customer }) {
  return (
    <FormDialog
      title={edit.title}
      submit={edit.submit}
      done={edit.done}
      refreshes={queryKeys.customers}
      item={customer}
      trigger={link(edit.open)}
      save={(read, _key, { id, version, referred_by, payer }) =>
        changeCustomer(id, {
          version,
          card: {
            kind: read("kind") as CardData["kind"],
            name: read("name"),
            short_name: read("short_name"),
            nip: read("nip"),
            regon: read("regon"),
            lines: readMany<CardData["lines"][number]>(read, "lines"),
            source: read("source") as NonNullable<CardData["source"]>,
            how_to_talk: read("how_to_talk"),
            // why: PUT zapisuje całość, więc to, czego tu nie ma, wraca takie, jakie było.
            referred_by: referred_by?.id ?? null,
            payer: payer?.id ?? null,
          },
        })
      }
    >
      {(mistake, opened) => (
        <>
          <ChoiceField label={fields.kind} name="kind" options={KIND_CHOICES} start={opened.kind} />
          <Field
            label={fields.name}
            name="name"
            maxLength={300}
            required
            defaultValue={opened.name}
            error={mistake("card.name")}
          />
          {LINES_OF_TEXT.map((field) => (
            <Field
              key={field.name}
              {...field}
              defaultValue={opened[field.name]}
              error={mistake(`card.${field.name}`)}
            />
          ))}
          <TextArea
            label={fields.howToTalk}
            hint={fields.howToTalkHint}
            name="how_to_talk"
            maxLength={2000}
            defaultValue={opened.how_to_talk}
          />
          <ManyField
            label={fields.lines}
            name="lines"
            options={LINE_CHOICES}
            start={opened.lines}
            error={mistake("card.lines")}
          />
          <ChoiceField
            label={fields.source}
            name="source"
            options={sourcesWith(opened.source)}
            start={opened.source}
          />
        </>
      )}
    </FormDialog>
  );
}

/** Karta z importu ma swoje źródło i zapis czegoś innego nie może go zgubić. */
const sourcesWith = (source: Customer["source"]) =>
  source === "IMPORT"
    ? [...SOURCE_CHOICES, { value: source, label: SOURCES[source] }]
    : SOURCE_CHOICES;

export function ChangeOwner({ customer }: { customer: Customer }) {
  const possible = useOwners();
  return (
    <FormDialog
      title={owners.title}
      submit={owners.submit}
      done={owners.done}
      refreshes={queryKeys.customers}
      item={customer}
      trigger={link(owners.open)}
      save={(read, _key, { id }) => changeOwner(id, read("owner_id"))}
    >
      {(_mistake, opened) =>
        possible.data ? (
          <ChoiceField
            label={fields.owner}
            name="owner_id"
            options={possible.data.map(({ id, name }) => ({ value: id, label: name }))}
            start={opened.owner_id}
          />
        ) : possible.isError ? (
          <LoadProblem question={possible} />
        ) : (
          <Skeleton label={owners.loading} lines={2} />
        )
      }
    </FormDialog>
  );
}

export function ArchiveCustomer({ customer }: { customer: Customer }) {
  return (
    <FormDialog
      title={archive.title}
      text={archive.text}
      submit={archive.submit}
      done={archive.done}
      refreshes={queryKeys.customers}
      item={customer.id}
      trigger={link(archive.open)}
      save={(_read, _key, id) => archiveCustomer(id)}
    >
      {() => null}
    </FormDialog>
  );
}
