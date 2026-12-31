import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import type { Line } from "@/shared/lines";
import { Skeleton } from "@/shared/ui/Skeleton";

import { cardTexts } from "../cardTexts";
import { useOwners } from "../hooks/useOwners";

interface Props {
  label: string;
  name: string;
  line?: Line | undefined;
  start: string;
  error?: string | undefined;
  onChange?: (person: string) => void;
}

/** Wybór osoby, która widzi sprawy tej linii. Czy widzi tę jedną rzecz, sprawdza serwer. */
export function PersonField({ label, name, line, start, error, onChange }: Props) {
  const people = useOwners(line);
  if (!people.data)
    return people.isError ? (
      <LoadProblem question={people} />
    ) : (
      <Skeleton label={cardTexts.give.loading} lines={2} />
    );
  const isKnown = people.data.some(({ id }) => id === start);
  return (
    <ChoiceField
      label={label}
      name={name}
      options={people.data.map(({ id, name: who }) => ({ value: id, label: who }))}
      start={isKnown ? start : ""}
      error={error && cardTexts.give.choose}
      {...(onChange && { onChange })}
    />
  );
}
