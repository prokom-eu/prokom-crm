import { clsx } from "clsx";
import { useState } from "react";

import { choicesOf } from "@/features/customers/lib/customers";
import { type Line, LINES } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Field } from "@/shared/ui/Field";

import type { Process } from "../api";
import type { Filters } from "../lib/cases";
import { texts } from "../texts";

interface Props {
  filters: Filters;
  onChange: (changed: Partial<Filters>) => void;
  processes: Process[];
  typed: string;
  onType: (text: string) => void;
}

export function CaseFilters({ filters, onChange, processes, typed, onType }: Props) {
  // Na telefonie filtry zajęłyby cały pierwszy ekran.
  const [isOpen, setIsOpen] = useState(false);
  // Linia z zapisanego widoku zostaje do wyboru także wtedy, gdy ktoś już jej nie ma:
  // inaczej nie dałoby się jej zdjąć.
  const picked = filters.line === "ALL" ? [] : [filters.line];
  const lines = [...new Set([...processes.map(({ line }) => line), ...picked])];
  const active = [filters.line !== "ALL", filters.whose !== "ALL", filters.state !== "OPEN"];
  return (
    <div className="flex flex-wrap items-end gap-3">
      <search className="w-full max-w-100 min-w-0">
        <Field
          label={texts.search}
          type="search"
          autoComplete="off"
          maxLength={100}
          value={typed}
          onChange={(event) => {
            onType(event.target.value);
          }}
        />
      </search>
      <Button
        tone="neutral"
        aria-expanded={isOpen}
        className="tablet:hidden"
        onClick={() => {
          setIsOpen(!isOpen);
        }}
      >
        {texts.showFilters(active.filter(Boolean).length)}
      </Button>
      <div className={clsx("flex flex-wrap items-end gap-3", !isOpen && "max-tablet:hidden")}>
        {lines.length > 1 && (
          <ChoiceGroup<Line | "ALL">
            label={texts.filters.line}
            options={[
              { value: "ALL", label: texts.allLines },
              ...lines.map((line) => ({ value: line, label: LINES[line] })),
            ]}
            value={filters.line}
            onChange={(line) => {
              onChange({ line });
            }}
          />
        )}
        <ChoiceGroup
          label={texts.filters.whose}
          options={choicesOf<Filters["whose"]>(texts.whose)}
          value={filters.whose}
          onChange={(whose) => {
            onChange({ whose });
          }}
        />
        <ChoiceGroup
          label={texts.filters.state}
          options={choicesOf<Filters["state"]>(texts.states)}
          value={filters.state}
          onChange={(state) => {
            onChange({ state });
          }}
        />
      </div>
    </div>
  );
}
