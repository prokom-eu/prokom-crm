import type { Metadata } from "next";

import { DuplicatesScreen } from "@/features/customers/components/DuplicatesScreen";

export const metadata: Metadata = { title: "Podwójne karty · PRO-KOM System" };

interface Props {
  searchParams: Promise<{ klient?: string | string[] }>;
}

export default async function DuplicatesPage({ searchParams }: Props) {
  const { klient } = await searchParams;
  return <DuplicatesScreen {...(typeof klient === "string" ? { customer: klient } : {})} />;
}
