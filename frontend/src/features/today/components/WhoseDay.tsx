import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";

import { fetchPeople, type Whose } from "../api";
import { texts } from "../texts";

interface Props {
  me: string;
  whose: Whose;
  onChange: (whose: Whose) => void;
}

/** Przełącznik właściciela: mój dzień, cała firma albo jedna osoba. */
export function WhoseDay({ me, whose, onChange }: Props) {
  const { data: people } = useQuery({ queryKey: queryKeys.dayPeople, queryFn: fetchPeople });
  const others = people?.filter(({ id }) => id !== me) ?? [];
  return (
    <ChoiceGroup<Whose>
      label={texts.whose.label}
      options={[
        { value: "MINE", label: texts.whose.MINE },
        { value: "COMPANY", label: texts.whose.COMPANY },
        ...others.map(({ id, name }) => ({ value: id, label: name })),
      ]}
      value={whose}
      onChange={onChange}
    />
  );
}
