import type { Metadata } from "next";

import { notFound } from "next/navigation";

import { DuplicatesScreen } from "@/features/customers/components/DuplicatesScreen";
import { isId } from "@/shared/isId";

export const metadata: Metadata = { title: "Podwójne karty · PRO-KOM System" };

interface Props {
  searchParams: Promise<{ klient?: string | string[] }>;
}

export default async function DuplicatesPage({ searchParams }: Props) {
  const { klient } = await searchParams;
  if (klient === undefined) return <DuplicatesScreen />;
  if (!isId(klient)) notFound();
  return <DuplicatesScreen customer={klient} />;
}
