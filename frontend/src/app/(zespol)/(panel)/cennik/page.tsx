import type { Metadata } from "next";

import { PriceListScreen } from "@/features/catalog/components/PriceListScreen";

export const metadata: Metadata = { title: "Cennik usług · PRO-KOM System" };

export default function PriceListPage() {
  return <PriceListScreen />;
}
