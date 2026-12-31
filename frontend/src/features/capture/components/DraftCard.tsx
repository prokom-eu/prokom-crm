import { Paperclip } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { customerAddress } from "@/features/customers/lib/customers";
import { formatPhone, formatWhen } from "@/shared/format";
import { Card } from "@/shared/ui/Card";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { Draft } from "../api";
import { texts } from "../texts";

const { list } = texts;
/** Jeden numer u wielu klientów to zwykle recepcja albo pomyłka: cała lista by nie pomogła. */
const MOST_CUSTOMERS = 3;
const LINK = "inline-flex min-h-11 items-center gap-2 text-primary-text underline";

/** Szkic: co ktoś zapisał, czego brakuje i co system rozpoznał sam. */
export function DraftCard({ draft, children }: { draft: Draft; children?: ReactNode }) {
  const { text, phone, phones, nips, customers, files } = draft;
  const digits = phone.replaceAll(/\D/g, "");
  // Numer z błędem nie jest nigdzie rozpoznany, a tylko człowiek może go poprawić.
  const isUnknown = phone && !phones.some((known) => known.endsWith(digits));
  return (
    <li>
      <Card className="flex flex-col gap-3">
        <div>
          <p className="text-lead font-name whitespace-pre-line">{text || phone || list.noText}</p>
          {text && isUnknown && <p className="mt-1">{list.typedPhone(phone)}</p>}
          <p className="mt-1 text-small text-ink-muted">
            {list.by(draft.author_name, formatWhen(draft.captured_at))}
          </p>
        </div>
        {(draft.waits_today || draft.missing.length > 0) && (
          <p className="flex flex-wrap gap-2">
            {draft.waits_today && <StatusBadge tone="danger">{list.waitsToday}</StatusBadge>}
            {draft.missing.map((what) => (
              <StatusBadge key={what} tone="warn">
                {list.missing[what]}
              </StatusBadge>
            ))}
          </p>
        )}
        {phones.length + nips.length + customers.length > 0 && (
          <div className="border-t border-hairline pt-2">
            <p className="text-small text-ink-muted">{list.check}</p>
            <p className="flex flex-wrap gap-x-5">
              {customers.slice(0, MOST_CUSTOMERS).map(({ id, name }) => (
                <Link key={id} href={customerAddress(id)} className={LINK}>
                  {name}
                </Link>
              ))}
              {customers.length > MOST_CUSTOMERS && (
                <span className="inline-flex min-h-11 items-center text-ink-muted">
                  {list.moreCustomers(customers.length - MOST_CUSTOMERS)}
                </span>
              )}
              {phones.map((number) => (
                <a key={number} href={`tel:${number}`} className={LINK}>
                  {formatPhone(number)}
                </a>
              ))}
              {nips.map((nip) => (
                <span key={nip} className="inline-flex min-h-11 items-center">
                  NIP {nip}
                </span>
              ))}
            </p>
          </div>
        )}
        {files.length > 0 && (
          <ul aria-label={texts.photos} className="flex flex-wrap gap-x-5">
            {files.map(({ id, name }) => (
              <li key={id} className="min-w-0">
                {/* Serwer zawsze oddaje plik do pobrania, nigdy jako stronę. */}
                <a href={`/api/v1/files/${id}`} download className={LINK}>
                  <Paperclip aria-hidden className="size-4 shrink-0" />
                  {name}
                </a>
              </li>
            ))}
          </ul>
        )}
        {children}
      </Card>
    </li>
  );
}
