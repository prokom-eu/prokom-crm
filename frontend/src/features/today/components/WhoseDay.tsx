import { useQuery } from "@tanstack/react-query";
import { useId } from "react";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchPeople, type Whose } from "../api";
import { texts } from "../texts";

interface Props {
  me: string;
  whose: Whose;
  onChange: (whose: Whose) => void;
}

/** Przełącznik właściciela. Lista, a nie przyciski, bo na telefonie cały zespół zasłoniłby sprawę. */
export function WhoseDay({ me, whose, onChange }: Props) {
  const id = useId();
  const { data: people } = useQuery({ queryKey: queryKeys.dayPeople, queryFn: fetchPeople });
  const others = people?.filter((one) => one.id !== me) ?? [];
  // Zanim lista się wczyta, albo gdy się nie wczyta, pole nie może twierdzić, że to mój dzień.
  const isKnown = ["MINE", "COMPANY", ...others.map((one) => one.id)].includes(whose);
  return (
    <div className="flex items-center gap-3">
      <label htmlFor={id} className="text-label font-name">
        {texts.whose.label}
      </label>
      <select
        id={id}
        value={whose}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        className="min-h-11.5 min-w-0 flex-1 rounded-field border border-field-line bg-field px-4 text-label font-name text-ink"
      >
        <option value="MINE">{texts.whose.MINE}</option>
        <option value="COMPANY">{texts.whose.COMPANY}</option>
        {!isKnown && <option value={whose}>{texts.whose.other}</option>}
        {others.map((one) => (
          <option key={one.id} value={one.id}>
            {one.name}
          </option>
        ))}
      </select>
    </div>
  );
}
