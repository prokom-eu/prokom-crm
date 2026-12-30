"use client";

import { Plus } from "lucide-react";

import { FormDialog } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { companyToday, formatDate } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addService, changeService, type Service, setRate } from "../api";
import { EVERY_LINE, type LineChoice } from "../lib/priceList";
import { texts } from "../texts";
import { RateFields, readRate } from "./RateFields";
import { readService, ServiceFields } from "./ServiceFields";

/** Po zapisie ekran sprawdza, czy filtr nie chowa usługi, która zmieniła linię. */
type OnLine = (line: LineChoice) => void;
const tell = (onLine: OnLine) => (read: Read) => {
  onLine((read("line") || EVERY_LINE) as LineChoice);
};

export function AddService({ onLine }: { onLine: OnLine }) {
  return (
    <FormDialog
      title={texts.add.title}
      submit={texts.add.submit}
      done={texts.add.done}
      refreshes={queryKeys.catalog}
      item={null}
      onSaved={tell(onLine)}
      save={(read, key) => addService({ service: readService(read), rate: readRate(read) }, key)}
      trigger={
        <Button>
          <Plus aria-hidden className="size-4.5" />
          {texts.add.open}
        </Button>
      }
    >
      {(mistake) => (
        <>
          <ServiceFields mistake={mistake} />
          <RateFields mistake={(name) => mistake(`rate.${name}`)} />
        </>
      )}
    </FormDialog>
  );
}

export function ChangeService({ service, onLine }: { service: Service; onLine: OnLine }) {
  return (
    <FormDialog
      title={texts.change.title}
      text={texts.change.text}
      submit={texts.change.submit}
      done={texts.change.done}
      refreshes={queryKeys.catalog}
      item={service}
      onSaved={tell(onLine)}
      // why: PUT zapisuje całość, a stawki VAT nie ma w formularzu, więc wraca taka, jaka była.
      save={(read, _key, { id, version, vat_rate }) =>
        changeService(id, { version, service: { ...readService(read), vat_rate } })
      }
      trigger={
        <Button tone="quiet" size="inRow" aria-label={texts.change.openNamed(service.name)}>
          {texts.change.open}
        </Button>
      }
    >
      {(mistake, opened) => <ServiceFields service={opened} mistake={mistake} />}
    </FormDialog>
  );
}

export function NewRate({ service }: { service: Service }) {
  return (
    <FormDialog
      title={texts.rate.title}
      text={texts.rate.text(service.name)}
      submit={texts.rate.submit}
      done={(read) => texts.rate.done(formatDate(read("valid_from")))}
      refreshes={queryKeys.catalog}
      item={service}
      save={(read, key, { id }) =>
        setRate(id, { rate: readRate(read), valid_from: read("valid_from") }, key)
      }
      trigger={
        <Button tone="quiet" size="inRow" aria-label={texts.rate.openNamed(service.name)}>
          {texts.rate.open}
        </Button>
      }
    >
      {(mistake, opened) => (
        <>
          <RateFields service={opened} mistake={(name) => mistake(`rate.${name}`)} />
          <Field
            label={texts.fields.from}
            name="valid_from"
            type="date"
            min={companyToday()}
            required
            defaultValue={companyToday()}
            error={mistake("valid_from")}
          />
        </>
      )}
    </FormDialog>
  );
}
