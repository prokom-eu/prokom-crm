import { useState } from "react";

import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";

interface Props<Value extends string> {
  label: string;
  name: string;
  options: { value: Value; label: string }[];
  start: Value;
  /** Gdy od odpowiedzi zależą inne pola. */
  onChange?: (value: Value) => void;
}

/** Wybór jednej z kilku możliwości, wysyłany razem z formularzem jak zwykłe pole. */
export function ChoiceField<Value extends string>(props: Props<Value>) {
  const { label, name, options, start, onChange } = props;
  const [value, setValue] = useState(start);
  return (
    <div className="flex flex-col gap-1.5">
      <span aria-hidden className="text-label font-name">
        {label}
      </span>
      <ChoiceGroup
        label={label}
        options={options}
        value={value}
        onChange={(chosen) => {
          setValue(chosen);
          onChange?.(chosen);
        }}
      />
      <input type="hidden" name={name} value={value} />
    </div>
  );
}
