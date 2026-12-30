"use client";

import { useQuery } from "@tanstack/react-query";
import { Copy } from "lucide-react";
import Link from "next/link";

import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

import { fetchDuplicates } from "../api";
import { DUPLICATES } from "../lib/customers";
import { texts } from "../texts";

const { pairs } = texts;

/** Są karty do porównania: wszystkie albo tylko te jednego klienta. Bez nich nic nie widać. */
export function DuplicateNotice({ customer }: { customer?: string }) {
  const { data } = useQuery({
    queryKey: queryKeys.duplicates(customer),
    queryFn: () => fetchDuplicates(customer),
  });
  if (!data?.pairs.length) return null;
  return (
    <Card className="flex flex-wrap items-center gap-4">
      <span className="flex size-11 shrink-0 items-center justify-center rounded-icon bg-warn-bg text-warn-text">
        <Copy aria-hidden className="size-5" />
      </span>
      <div className="min-w-0 flex-1 basis-64">
        <h2 className="font-name">{pairs.title}</h2>
        <p className="text-small text-ink-muted">{customer ? pairs.textForOne : pairs.text}</p>
      </div>
      <Button asChild tone="neutral">
        <Link href={customer ? `${DUPLICATES}?klient=${customer}` : DUPLICATES}>{pairs.open}</Link>
      </Button>
    </Card>
  );
}
