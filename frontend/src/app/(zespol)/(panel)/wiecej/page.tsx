import type { Metadata } from "next";

import { MoreScreen } from "@/features/shell/components/MoreScreen";

export const metadata: Metadata = { title: "Więcej · PRO-KOM System" };

export default function MorePage() {
  return <MoreScreen />;
}
