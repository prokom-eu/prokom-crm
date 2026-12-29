"use client";

import { Plus } from "lucide-react";

import { companyToday } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addService, changeService, type Service, setRate } from "../api";
import { texts } from "../texts";
import { FormDialog } from "./FormDialog";
import { RateFields, readRate } from "./RateFields";
import { readService, ServiceFields } from "./ServiceFields";

export function AddService() {
  return (
    <FormDialog
      title={texts.add.title}
      submit={texts.add.submit}
      done={texts.add.done}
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

export function ChangeService({ service }: { service: Service }) {
  const { id, name, version, vat_rate } = service;
  return (
    <FormDialog
      title={texts.change.title}
      text={texts.change.text}
      submit={texts.change.submit}
      done={texts.change.done}
      // why: PUT zapisuje całość, a stawki VAT nie ma w formularzu, więc wraca taka, jaka była.
      save={(read) => changeService(id, { version, service: { ...readService(read), vat_rate } })}
      trigger={
        <Button tone="quiet" size="inRow" aria-label={texts.change.openNamed(name)}>
          {texts.change.open}
        </Button>
      }
    >
      {(mistake) => <ServiceFields service={service} mistake={mistake} />}
    </FormDialog>
  );
}

export function NewRate({ service }: { service: Service }) {
  return (
    <FormDialog
      title={texts.rate.title}
      text={texts.rate.text(service.name)}
      submit={texts.rate.submit}
      done={texts.rate.done}
      save={(read, key) =>
        setRate(service.id, { rate: readRate(read), valid_from: read("valid_from") }, key)
      }
      trigger={
        <Button tone="quiet" size="inRow" aria-label={texts.rate.openNamed(service.name)}>
          {texts.rate.open}
        </Button>
      }
    >
      {(mistake) => (
        <>
          <RateFields service={service} mistake={(name) => mistake(`rate.${name}`)} />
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
