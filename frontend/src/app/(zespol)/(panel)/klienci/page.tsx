import type { Metadata } from "next";

import { CustomersScreen } from "@/features/customers/components/CustomersScreen";

export const metadata: Metadata = { title: "Klienci · PRO-KOM System" };

export default function CustomersPage() {
  return <CustomersScreen />;
}
