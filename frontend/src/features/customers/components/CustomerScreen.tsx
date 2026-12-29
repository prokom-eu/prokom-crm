"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";

import { type Customer, fetchCustomer } from "../api";
import { cardTexts } from "../cardTexts";
import { CUSTOMERS_EDIT } from "../permissions";
import { Addresses } from "./Addresses";
import { CustomerData } from "./CustomerData";
import { CustomerHeading } from "./CustomerHeading";
import { DuplicateNotice } from "./DuplicateNotice";
import { MergeNotice } from "./MergeNotice";
import { People } from "./People";
import { Timeline } from "./Timeline";

export function CustomerScreen({ id }: { id: string }) {
  const { data: me } = useMe();
  const question = useQuery({ queryKey: queryKeys.customer(id), queryFn: () => fetchCustomer(id) });
  const customer = question.data;
  if (isRefused(question.error)) return <MissingScreen />;
  const mayEdit = me?.permissions.includes(CUSTOMERS_EDIT) ?? false;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div>
        <Button asChild tone="quiet" size="inRow">
          <Link href="/klienci">
            <ArrowLeft aria-hidden className="size-4.5" />
            {cardTexts.back}
          </Link>
        </Button>
      </div>
      {question.isPending && <Skeleton label={cardTexts.loading} lines={6} />}
      {question.isError && !customer && <LoadProblem question={question} />}
      {customer && <CustomerCard customer={customer} mayEdit={mayEdit} />}
    </main>
  );
}

function CustomerCard({ customer, mayEdit }: { customer: Customer; mayEdit: boolean }) {
  // Karta z archiwum jest do czytania. Zgodę cofa się na niej tak samo.
  const canEdit = mayEdit && customer.state === "ACTIVE";
  return (
    <>
      <CustomerHeading customer={customer} />
      {canEdit && <DuplicateNotice customer={customer.id} />}
      {canEdit && customer.undoable_merge && <MergeNotice merge={customer.undoable_merge} />}
      {/* W telefonie najpierw to, co potrzebne przed rozmową, a historia na końcu. */}
      <div className="grid items-start gap-4.5 desktop:grid-cols-[2fr_1fr]">
        <div className="flex min-w-0 flex-col gap-4.5 desktop:order-2">
          <Card>
            <h2 className="text-heading font-bold">{cardTexts.talk.title}</h2>
            <p className="mt-1.5 whitespace-pre-line text-ink-muted">
              {customer.how_to_talk || cardTexts.talk.none}
            </p>
          </Card>
          <CustomerData customer={customer} canEdit={canEdit} />
          <Addresses customer={customer} canEdit={canEdit} />
        </div>
        <div className="flex min-w-0 flex-col gap-4.5">
          <People customer={customer} canEdit={canEdit} canWithdraw={mayEdit} />
          <Timeline customer={customer.id} />
        </div>
      </div>
    </>
  );
}
