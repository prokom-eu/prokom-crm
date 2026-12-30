import { useState } from "react";

import { useCustomerSearch } from "@/features/customers/hooks/useCustomerSearch";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { Skeleton } from "@/shared/ui/Skeleton";

import { texts } from "../texts";

const { add } = texts;
const MOST = 5;
// why: klik usuwa kliknięty przycisk, a fokus nie ma wracać na początek okna.
const focusIt = (element: HTMLElement | null) => element?.focus();

interface Known {
  id: string;
  name: string;
}

interface Props {
  /** Obecny klient. Zostaje, dopóki nikt nie wybierze innego. */
  start?: Known | null;
  hint?: string;
  error?: string | undefined;
}

export function CustomerField({ start = null, hint = add.customerHint, error }: Props) {
  const [typed, setTyped] = useState("");
  const [chosen, setChosen] = useState<Known | null>(start);
  const [isChanging, setIsChanging] = useState(false);
  if (chosen)
    return (
      <div>
        <span className="text-label font-name">{add.customer}</span>
        <div className="flex items-center justify-between gap-3">
          <span className="min-w-0">{chosen.name}</span>
          <Button
            ref={chosen === start ? undefined : focusIt}
            tone="quiet"
            size="inRow"
            onClick={() => {
              setChosen(null);
              setIsChanging(true);
            }}
          >
            {add.change}
          </Button>
        </div>
        {error && <p className="text-small text-danger-text">{error}</p>}
        {chosen !== start && <input type="hidden" name="customer_id" value={chosen.id} />}
      </div>
    );
  return (
    <div className="flex flex-col gap-2">
      <Field
        ref={isChanging ? focusIt : undefined}
        label={add.customer}
        hint={start ? add.customerStays(start.name) : hint}
        type="search"
        maxLength={100}
        value={typed}
        onChange={(event) => {
          setTyped(event.target.value);
        }}
        onKeyDown={(event) => {
          // why: Enter w tym polu szuka, a nie zapisuje całej sprawy bez klienta.
          if (event.key === "Enter") event.preventDefault();
        }}
      />
      {typed.trim() && <Found typed={typed} onChoose={setChosen} />}
    </div>
  );
}

function Found({ typed, onChoose }: { typed: string; onChoose: (customer: Known) => void }) {
  const { found, rows, isSearching } = useCustomerSearch("ALL", typed);
  if (isSearching && !rows) return <Skeleton label={add.searching} />;
  if (found.isError) return <LoadProblem question={found} />;
  if (!rows?.length) return <p role="status">{!isSearching && add.noCustomer}</p>;
  return (
    <ul className="flex flex-col">
      {rows.slice(0, MOST).map(({ id, name, city }) => (
        <li key={id} className="border-b border-hairline last:border-0">
          <button
            type="button"
            className="flex min-h-11 w-full flex-col justify-center rounded-field px-2 py-1 text-left"
            onClick={() => {
              onChoose({ id, name });
            }}
          >
            <span className="font-name">{name}</span>
            {city && <span className="text-small text-ink-muted">{city}</span>}
          </button>
        </li>
      ))}
    </ul>
  );
}
