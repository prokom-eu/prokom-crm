import type { Customer, Takeable } from "../api";
import { duplicateTexts as texts } from "../duplicateTexts";
import { type Choice, choicesFor, KEPT } from "../lib/duplicates";

interface Props {
  first: Customer;
  second: Customer;
  taken: Takeable[];
  onChange: (taken: Takeable[]) => void;
}

const ROW =
  "grid grid-cols-2 items-center gap-2.5 border-t border-hairline py-3 tablet:grid-cols-[8rem_1fr_1fr] tablet:gap-3.5";
const NAME = "col-span-2 text-small text-ink-muted tablet:col-span-1";

/** Każdy wiersz to jeden wybór. Zostaje pierwsza karta, z drugiej bierzemy wskazane pola. */
export function CompareTable({ first, second, taken, onChange }: Props) {
  return (
    <div className="min-w-0 wrap-anywhere">
      <div aria-hidden className="grid grid-cols-2 gap-2.5 pb-3 tablet:grid-cols-[8rem_1fr_1fr]">
        <span className="hidden tablet:block" />
        <span className="font-name">{texts.first}</span>
        <span className="font-name">{texts.second}</span>
      </div>
      {choicesFor(first, second).map((choice) => (
        <Row
          key={choice.field}
          choice={choice}
          values={[choice.value(first), choice.value(second)]}
          isSecond={taken.includes(choice.field)}
          onChange={(isSecond) => {
            const others = taken.filter((field) => field !== choice.field);
            onChange(isSecond ? [...others, choice.field] : others);
          }}
        />
      ))}
      {KEPT.map(({ label, value }) => (
        <div key={label} className={ROW}>
          <p className={NAME}>
            {label}, {texts.both}
          </p>
          <p className="px-4">{value(first) || texts.empty}</p>
          <p className="px-4">{value(second) || texts.empty}</p>
        </div>
      ))}
    </div>
  );
}

interface RowProps {
  choice: Choice;
  values: [string, string];
  isSecond: boolean;
  onChange: (isSecond: boolean) => void;
}

function Row({ choice, values, isSecond, onChange }: RowProps) {
  const [first, second] = values;
  const options = [
    { card: texts.first, value: first, isTheSecond: false },
    { card: texts.second, value: second, isTheSecond: true },
  ];
  return (
    <div role="radiogroup" aria-label={choice.label} className={ROW}>
      <span aria-hidden className={NAME}>
        {choice.label}
      </span>
      {options.map(({ card, value, isTheSecond }) => (
        <label
          key={card}
          className="relative flex min-h-12 cursor-pointer items-center rounded-field bg-neutral px-4 py-2 font-name ring-primary-text has-checked:bg-primary-soft has-checked:ring-2 has-disabled:cursor-not-allowed has-disabled:text-ink-muted"
        >
          <input
            type="radio"
            name={choice.field}
            aria-label={`${card}: ${value || texts.empty}`}
            checked={isSecond === isTheSecond}
            // Puste pole niczego nie zastąpi, więc nie ma czego wybierać.
            disabled={!value}
            onChange={() => {
              onChange(isTheSecond);
            }}
            className="absolute inset-0 appearance-none rounded-field"
          />
          {value || texts.empty}
        </label>
      ))}
    </div>
  );
}
