import { useState } from "react";

interface Props<Value extends string> {
  label: string;
  name: string;
  options: { value: Value; label: string }[];
  start: readonly Value[];
  error?: string | undefined;
}

/** Kilka odpowiedzi naraz. W formularzu to jedno pole z wartościami po przecinku (`readMany`). */
export function ManyField<Value extends string>(props: Props<Value>) {
  const { label, name, options, start, error } = props;
  const [chosen, setChosen] = useState<readonly Value[]>(start);
  const toggle = (value: Value) => {
    setChosen((before) =>
      before.includes(value) ? before.filter((one) => one !== value) : [...before, value],
    );
  };
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-label font-name">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map(({ value, label: text }) => (
          <label
            key={value}
            className="press relative flex min-h-11 cursor-pointer items-center rounded-pill bg-neutral px-4.5 py-2 text-label font-name has-checked:bg-primary has-checked:text-on-primary"
          >
            <input
              type="checkbox"
              checked={chosen.includes(value)}
              onChange={() => {
                toggle(value);
              }}
              // why: cały napis jest celem, a ramkę fokusu rysuje przeglądarka wokół niego.
              className="absolute inset-0 cursor-pointer appearance-none rounded-pill"
            />
            {text}
          </label>
        ))}
      </div>
      {error && <p className="mt-1.5 text-small text-danger-text">{error}</p>}
      <input type="hidden" name={name} value={chosen.join(",")} />
    </fieldset>
  );
}
