import type { Metadata } from "next";

import { AccountScreen } from "@/features/account/components/AccountScreen";

export const metadata: Metadata = { title: "Moje konto · PRO-KOM System" };

export default function AccountPage() {
  return <AccountScreen />;
}
