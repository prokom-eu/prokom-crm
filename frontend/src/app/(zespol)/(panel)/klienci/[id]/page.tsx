import type { Metadata } from "next";

import { CustomerScreen } from "@/features/customers/components/CustomerScreen";

export const metadata: Metadata = { title: "Klient · PRO-KOM System" };

export default async function CustomerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <CustomerScreen id={id} />;
}
