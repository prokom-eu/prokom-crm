import { useQuery } from "@tanstack/react-query";

import { ActionButton } from "@/features/forms/components/ActionButton";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Field } from "@/shared/ui/Field";

import { fetchViews, removeView, saveView } from "../api";
import { addressOf, type Filters, filtersOfView, NO_FILTERS, viewOf } from "../lib/cases";
import { texts } from "../texts";

const { saved } = texts;

interface Props {
  filters: Filters;
  onChange: (changed: Partial<Filters>) => void;
}

/** Filtry pod własną nazwą. Idą za osobą na każde urządzenie. */
export function SavedViews({ filters, onChange }: Props) {
  const { data: views, isError } = useQuery({
    queryKey: queryKeys.caseViews,
    queryFn: fetchViews,
  });
  if (!views) return isError ? <p>{saved.failed}</p> : null;

  const here = addressOf(filters);
  const chosen = views.find((view) => addressOf(filtersOfView(view)) === here);
  const isUsual = here === addressOf(NO_FILTERS);
  if (!views.length && isUsual) return null;
  return (
    <div className="flex flex-wrap items-center gap-3">
      {views.length > 0 && (
        <ChoiceGroup
          label={saved.label}
          options={views.map(({ id, name }) => ({ value: id, label: name }))}
          value={chosen?.id ?? ""}
          onChange={(id) => {
            const view = views.find((one) => one.id === id);
            if (view) onChange(filtersOfView(view));
          }}
        />
      )}
      {chosen && (
        <ActionButton
          tone="quiet"
          act={() => removeView(chosen.id)}
          done={saved.removed}
          refreshes={queryKeys.caseViews}
        >
          {saved.remove}
        </ActionButton>
      )}
      {!chosen && !isUsual && <SaveView filters={filters} />}
    </div>
  );
}

const SaveView = ({ filters }: Pick<Props, "filters">) => (
  <FormDialog
    title={saved.save}
    text={saved.lead}
    trigger={<Button tone="quiet">{saved.save}</Button>}
    submit={saved.submit}
    done={saved.done}
    refreshes={queryKeys.caseViews}
    item={filters}
    save={(read, _key, chosen) => saveView({ name: read("name"), ...viewOf(chosen) })}
  >
    {(mistake) => (
      <Field label={saved.name} name="name" maxLength={60} required error={mistake("name")} />
    )}
  </FormDialog>
);
