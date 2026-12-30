import type { Metadata } from "next";

import { ProductsScreen } from "@/features/catalog/components/ProductsScreen";

export const metadata: Metadata = { title: "Katalog produktów · PRO-KOM System" };

export default function ProductsPage() {
  return <ProductsScreen />;
}
