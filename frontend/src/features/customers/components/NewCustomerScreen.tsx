"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";

import { useOwners } from "../hooks/useOwners";
import { CUSTOMERS_EDIT } from "../permissions";
import { texts } from "../texts";
import { NewCustomerForm } from "./NewCustomerForm";

const { add } = texts;

export function NewCustomerScreen() {
  const { data: me } = useMe();
  const owners = useOwners();
  const mayAdd = me?.permissions.includes(CUSTOMERS_EDIT);
  if (isRefused(owners.error) || mayAdd === false) return <MissingScreen />;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div>
        <Button asChild tone="quiet" size="inRow">
          <Link href="/klienci">
            <ArrowLeft aria-hidden className="size-4.5" />
            {add.back}
          </Link>
        </Button>
      </div>
      <ScreenHeading title={add.title} lead={add.lead} />
      {owners.isError && !owners.data && <LoadProblem question={owners} />}
      {me && owners.data ? (
        <NewCustomerForm owners={owners.data} me={me.id} />
      ) : (
        !owners.isError && <Skeleton label={texts.list.loading} lines={6} />
      )}
    </main>
  );
}
