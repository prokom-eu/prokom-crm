import Link from "next/link";

import { SystemStatus } from "@/features/system-status/components/SystemStatus";
import { Button } from "@/shared/ui/Button";

// Tymczasowy start: menu i pasek zastępują go w części D kroku 0.6.
export default function PanelHomePage() {
  return (
    <main className="flex flex-col items-start gap-5 px-4 py-6 tablet:px-10">
      <h1 className="text-screen leading-none font-bold">PRO-KOM System</h1>
      <SystemStatus />
      <div className="flex flex-wrap gap-2.5">
        <Button asChild tone="neutral">
          <Link href="/konto">Moje konto</Link>
        </Button>
        <Button asChild tone="neutral">
          <Link href="/wyglad">Wygląd</Link>
        </Button>
      </div>
    </main>
  );
}
