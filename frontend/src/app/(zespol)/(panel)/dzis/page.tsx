import type { Metadata } from "next";

import { TodayScreen } from "@/features/today/components/TodayScreen";

export const metadata: Metadata = { title: "Dziś · PRO-KOM System" };

export default function TodayPage() {
  return <TodayScreen />;
}
