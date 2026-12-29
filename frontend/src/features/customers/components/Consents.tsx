import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatDate, formatPhone } from "@/shared/format";
import { Button } from "@/shared/ui/Button";

import { type Consent, type Person, withdrawConsent } from "../api";
import { cardTexts, CHANNELS, CONSENT_SOURCES, PURPOSES } from "../cardTexts";
import { GiveConsent } from "./GiveConsent";

const { consents } = cardTexts;
const nameOf = ({ channel, purpose }: Consent) => `${CHANNELS[channel]}: ${PURPOSES[purpose]}`;

interface Props {
  person: Person;
  canEdit: boolean;
  canWithdraw: boolean;
}

/** Zgody jednej osoby. Cofnąć można każdą, także na karcie z archiwum. */
export function Consents({ person, canEdit, canWithdraw }: Props) {
  return (
    <div className="mt-1 rounded-field bg-neutral px-4 py-2.5">
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <h4 className="text-label font-name">{consents.title}</h4>
        {canEdit && (person.phone || person.email) && <GiveConsent person={person} />}
      </div>
      {person.consents.length === 0 && (
        <p className="pb-1 text-small text-ink-muted">{consents.none}</p>
      )}
      <ul>
        {person.consents.map((consent) => (
          <li key={consent.id} className="flex flex-wrap items-center justify-between gap-x-4 py-1">
            <p className="min-w-0 text-small">
              <span className="block font-name">{nameOf(consent)}</span>
              <span className="text-ink-muted">
                {formatPhone(consent.given_for)} {stateOf(consent)}.{" "}
                {consents.proof(CONSENT_SOURCES[consent.source], consent.text_version)}
              </span>
            </p>
            {canWithdraw && !consent.withdrawn_at && <Withdraw consent={consent} />}
          </li>
        ))}
      </ul>
    </div>
  );
}

function stateOf({ given_at, withdrawn_at, ended_by_new_address }: Consent) {
  if (!withdrawn_at) return consents.since(formatDate(given_at));
  const ended = ended_by_new_address ? consents.otherAddress : consents.withdrawn;
  return ended(formatDate(withdrawn_at));
}

function Withdraw({ consent }: { consent: Consent }) {
  const { withdraw } = consents;
  return (
    <FormDialog
      title={withdraw.title}
      text={withdraw.text}
      submit={withdraw.submit}
      done={withdraw.done}
      refreshes={queryKeys.customers}
      item={consent.id}
      trigger={
        <Button tone="quiet" size="inRow" aria-label={`${withdraw.open}: ${nameOf(consent)}`}>
          {withdraw.open}
        </Button>
      }
      save={(_read, _key, id) => withdrawConsent(id)}
    >
      {() => null}
    </FormDialog>
  );
}
