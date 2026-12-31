import { RadioGroup } from "radix-ui";

export interface Choice<Value extends string> {
  value: Value;
  label: string;
}

interface Props<Value extends string> {
  label: string;
  options: readonly Choice<Value>[];
  /** Pusta, dopóki nikt nie wybrał. */
  value: Value | "";
  onChange: (value: Value) => void;
}

/** Jedna odpowiedź z kilku krótkich. Strzałki zmieniają wybór. */
export function ChoiceGroup<Value extends string>(props: Props<Value>) {
  const { label, options, value, onChange } = props;
  return (
    <RadioGroup.Root
      aria-label={label}
      value={value}
      onValueChange={(chosen) => {
        const option = options.find((known) => known.value === chosen);
        if (option) onChange(option.value);
      }}
      className="flex flex-wrap gap-1 rounded-row bg-neutral p-1"
    >
      {options.map((option) => (
        <RadioGroup.Item
          key={option.value}
          value={option.value}
          className="press min-h-11 min-w-0 flex-auto rounded-field px-2 wrap-break-word py-1.5 text-label font-name data-[state=checked]:bg-field data-[state=checked]:shadow-choice"
        >
          {option.label}
        </RadioGroup.Item>
      ))}
    </RadioGroup.Root>
  );
}
