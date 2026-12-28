import type { Metadata } from "next";

import { AppearanceForm } from "@/features/appearance/components/AppearanceForm";
import { texts } from "@/features/appearance/texts";

export const metadata: Metadata = { title: "Wygląd · PRO-KOM System" };

export default function AppearancePage() {
  return (
    <main className="flex flex-col gap-5 px-4 py-6 tablet:px-10">
      <div>
        <h1 className="text-screen leading-none font-bold">{texts.title}</h1>
        <p className="mt-3 text-lead text-ink-muted">{texts.lead}</p>
      </div>
      <AppearanceForm />
    </main>
  );
}
