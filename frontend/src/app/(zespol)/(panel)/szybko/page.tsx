import type { Metadata } from "next";

import { DraftsScreen } from "@/features/capture/components/DraftsScreen";

export const metadata: Metadata = { title: "Do uzupełnienia · PRO-KOM System" };

export default function DraftsPage() {
  return <DraftsScreen />;
}
