import type { Metadata } from "next";

import { NewCustomerScreen } from "@/features/customers/components/NewCustomerScreen";

export const metadata: Metadata = { title: "Nowy klient · PRO-KOM System" };

export default function NewCustomerPage() {
  return <NewCustomerScreen />;
}
