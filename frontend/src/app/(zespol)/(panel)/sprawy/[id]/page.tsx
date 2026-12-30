import type { Metadata } from "next";

import { notFound } from "next/navigation";

import { CaseScreen } from "@/features/cases/components/CaseScreen";
import { isId } from "@/shared/isId";

export const metadata: Metadata = { title: "Sprawa · PRO-KOM System" };

export default async function CasePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!isId(id)) notFound();
  return <CaseScreen id={id} />;
}
