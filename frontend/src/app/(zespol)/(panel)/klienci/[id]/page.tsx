import type { Metadata } from "next";

import { notFound } from "next/navigation";

import { CustomerScreen } from "@/features/customers/components/CustomerScreen";
import { isId } from "@/shared/isId";

export const metadata: Metadata = { title: "Klient · PRO-KOM System" };

export default async function CustomerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!isId(id)) notFound();
  return <CustomerScreen id={id} />;
}
