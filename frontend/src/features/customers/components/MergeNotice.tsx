import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

import { type Customer, undoMerge } from "../api";
import { cardTexts } from "../cardTexts";

const { merge: texts } = cardTexts;

export function MergeNotice({ merge }: { merge: NonNullable<Customer["undoable_merge"]> }) {
  return (
    <Card className="flex flex-wrap items-center gap-4">
      <div className="min-w-0 flex-1 basis-64">
        <h2 className="font-name">{texts.title(merge.source.name)}</h2>
        <p className="text-small text-ink-muted">{texts.text}</p>
      </div>
      <FormDialog
        title={texts.ask}
        text={texts.askText}
        submit={texts.submit}
        done={texts.done}
        refreshes={queryKeys.customers}
        item={merge.id}
        trigger={<Button tone="neutral">{texts.open}</Button>}
        save={(_read, _key, id) => undoMerge(id)}
      >
        {() => null}
      </FormDialog>
    </Card>
  );
}
