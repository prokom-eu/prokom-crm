import type { Metadata } from "next";

import { ProductScreen } from "@/features/catalog/components/ProductScreen";

export const metadata: Metadata = { title: "Produkt · PRO-KOM System" };

export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ProductScreen id={id} />;
}
