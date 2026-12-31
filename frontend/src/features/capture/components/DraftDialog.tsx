import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { queryKeys } from "@/shared/api/queryKeys";
import { Field } from "@/shared/ui/Field";
import { Skeleton } from "@/shared/ui/Skeleton";
import { TextArea } from "@/shared/ui/TextArea";

import { changeDraft, type Draft, fetchHolders, handOver, rejectDraft } from "../api";
import { LONGEST_TEXT } from "../lib/capture";
import { texts } from "../texts";
import { FinishDraft } from "./FinishDraft";

const { actions } = texts;
const choices = [
  { value: "NO", label: actions.change.canWait },
  { value: "YES", label: actions.change.today },
];

interface Props {
  draft: Draft;
  onClose: () => void;
}

type What = keyof typeof DIALOGS;
export type Ask = (what: What, draft: Draft) => void;

/** Jedno okno nad listą: szkic może z niej zejść, zanim ktoś przeczyta, dlaczego się nie udało. */
export function useDraftDialog(drafts: Draft[]) {
  const [asked, setAsked] = useState<{ what: What; draft: Draft }>();
  const ask: Ask = (what, draft) => {
    setAsked({ what, draft });
  };
  if (!asked) return { ask, dialog: null };
  const Chosen = DIALOGS[asked.what];
  const dialog = (
    <Chosen
      draft={drafts.find(({ id }) => id === asked.draft.id) ?? asked.draft}
      onClose={() => {
        setAsked(undefined);
      }}
    />
  );
  return { ask, dialog };
}

const Change = ({ draft, onClose }: Props) => (
  <FormDialog
    title={actions.change.title}
    submit={actions.change.submit}
    done={actions.change.done}
    refreshes={queryKeys.drafts}
    item={draft}
    onClose={onClose}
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
        <TextArea label={texts.text} name="text" maxLength={LONGEST_TEXT} defaultValue={text} />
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

const HandOver = ({ draft, onClose }: Props) => (
  <FormDialog
    title={actions.hand.title}
    text={actions.hand.text}
    submit={actions.hand.submit}
    done={actions.hand.done}
    refreshes={queryKeys.drafts}
    item={draft}
    onClose={onClose}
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

const Reject = ({ draft, onClose }: Props) => (
  <FormDialog
    title={actions.reject.title}
    text={actions.reject.text}
    submit={actions.reject.submit}
    done={actions.reject.done}
    refreshes={queryKeys.drafts}
    item={draft}
    onClose={onClose}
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

const DIALOGS = { finish: FinishDraft, change: Change, hand: HandOver, reject: Reject };
