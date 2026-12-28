"use client";

import { useState } from "react";

import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Dialog } from "@/shared/ui/Dialog";
import { Field } from "@/shared/ui/Field";
import { Switch } from "@/shared/ui/Switch";
import { useToast } from "@/shared/ui/Toast";

import { LONG_NAME } from "../sample";

const MODES = [
  { value: "light", label: "Jasny" },
  { value: "dark", label: "Ciemny" },
  { value: "system", label: "Jak w systemie" },
] as const;

export function ControlsSection() {
  const [mode, setMode] = useState<(typeof MODES)[number]["value"]>("light");
  const [isOn, setIsOn] = useState(true);
  const toast = useToast();

  return (
    <div className="grid gap-5 tablet:grid-cols-2">
      <Card aria-label="Pola">
        <div className="flex flex-col gap-5">
          <Field label="Klient" defaultValue={LONG_NAME} hint="Zacznij pisać nazwę albo NIP" />
          <Field label="Telefon" defaultValue="12 34" error="Numer ma dziewięć cyfr" />
          <Field label="Kod z aplikacji" code inputMode="numeric" placeholder="000000" />
        </div>
      </Card>
      <Card aria-label="Przyciski i wybór">
        <div className="flex flex-col gap-5">
          <div className="flex flex-wrap gap-2.5">
            <Button
              onClick={() => {
                toast.show("Oferta wysłana", { undo: () => undefined });
              }}
            >
              Wyślij ofertę
            </Button>
            <Dialog
              title={`Usunąć szkic dla ${LONG_NAME}?`}
              text="Szkic zniknie z listy. Wysłane oferty zostają."
              trigger={<Button tone="neutral">Usuń szkic</Button>}
            >
              <Button>Usuń szkic</Button>
            </Dialog>
            <Button busy>Zapisuję</Button>
            <Button disabled>Niedostępny</Button>
          </div>
          <ChoiceGroup label="Tryb" options={MODES} value={mode} onChange={setMode} />
          <Switch label="Przypomnij mi dzień przed terminem" checked={isOn} onChange={setIsOn} />
          <Button size="large" wide>
            Dalej
          </Button>
        </div>
      </Card>
    </div>
  );
}
