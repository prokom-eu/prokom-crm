import type { Metadata } from "next";

import { CasesScreen } from "@/features/cases/components/CasesScreen";

export const metadata: Metadata = { title: "Sprawy · PRO-KOM System" };

export default function CasesPage() {
  return <CasesScreen />;
}
