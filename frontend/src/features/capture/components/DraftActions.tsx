import { useQuery } from "@tanstack/react-query";

import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { Skeleton } from "@/shared/ui/Skeleton";
import { TextArea } from "@/shared/ui/TextArea";

import { changeDraft, type Draft, fetchHolders, handOver, rejectDraft } from "../api";
import { texts } from "../texts";
import { FinishDraft } from "./FinishDraft";

const { actions } = texts;
const trigger = (label: string) => (
  <Button tone="quiet" size="inRow">
    {label}
  </Button>
);
const choices = [
  { value: "NO", label: actions.change.canWait },
  { value: "YES", label: actions.change.today },
];

/** Szkic kończy się na trzy sposoby: dokończony, oddany komuś albo odrzucony z powodem. */
export const DraftActions = ({ draft }: { draft: Draft }) => (
  <div className="flex flex-wrap items-center gap-x-5 gap-y-1 border-t border-hairline pt-3">
    <FinishDraft draft={draft} />
    <Change draft={draft} />
    <HandOver draft={draft} />
    <Reject draft={draft} />
  </div>
);

const Change = ({ draft }: { draft: Draft }) => (
  <FormDialog
    title={actions.change.title}
    submit={actions.change.submit}
    done={actions.change.done}
    refreshes={queryKeys.drafts}
    item={draft}
    trigger={trigger(actions.change.open)}
    save={(read, _key, { id, version }) =>
      changeDraft(id, {
        version,
        draft: {
          text: read("text"),
          phone: read("phone"),
          waits_today: read("waits") === "YES",
        },
      })
    }
  >
    {(mistake, { text, phone, waits_today }) => (
      <>
        <TextArea label={texts.text} name="text" maxLength={5000} defaultValue={text} />
        <Field
          label={texts.phone}
          name="phone"
          type="tel"
          maxLength={50}
          defaultValue={phone}
          error={mistake("draft.phone")}
        />
        <ChoiceField
          label={actions.change.waits}
          name="waits"
          options={choices}
          start={waits_today ? "YES" : "NO"}
        />
      </>
    )}
  </FormDialog>
);

const HandOver = ({ draft }: { draft: Draft }) => (
  <FormDialog
    title={actions.hand.title}
    text={actions.hand.text}
    submit={actions.hand.submit}
    done={actions.hand.done}
    refreshes={queryKeys.drafts}
    item={draft}
    trigger={trigger(actions.hand.open)}
    save={(read, _key, { id }) => handOver(id, read("holder"))}
  >
    {(mistake, { holder_id }) => (
      <Holders current={holder_id} error={mistake("holder_id") && actions.hand.choose} />
    )}
  </FormDialog>
);

function Holders({ current, error }: { current: string; error: string | undefined }) {
  const people = useQuery({ queryKey: queryKeys.draftHolders, queryFn: fetchHolders });
  if (people.isError && !people.data) return <LoadProblem question={people} />;
  if (!people.data) return <Skeleton label={actions.hand.loading} lines={2} />;
  const others = people.data.filter(({ id }) => id !== current);
  if (others.length === 0) return <p>{actions.hand.nobody}</p>;
  return (
    <ChoiceField
      label={actions.hand.who}
      name="holder"
      options={others.map(({ id, name }) => ({ value: id, label: name }))}
      start=""
      error={error}
    />
  );
}

const Reject = ({ draft }: { draft: Draft }) => (
  <FormDialog
    title={actions.reject.title}
    text={actions.reject.text}
    submit={actions.reject.submit}
    done={actions.reject.done}
    refreshes={queryKeys.drafts}
    item={draft}
    trigger={trigger(actions.reject.open)}
    save={(read, _key, { id, version }) => rejectDraft(id, { version, reason: read("reason") })}
  >
    {(mistake) => (
      <Field
        label={actions.reject.why}
        hint={actions.reject.example}
        name="reason"
        maxLength={300}
        required
        error={mistake("reason")}
      />
    )}
  </FormDialog>
);
