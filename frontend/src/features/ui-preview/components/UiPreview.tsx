import { Logo } from "@/shared/ui/Logo";
import { ToastProvider } from "@/shared/ui/Toast";

import { ContentSection } from "./ContentSection";
import { ControlsSection } from "./ControlsSection";
import { StatesSection } from "./StatesSection";

export function UiPreview() {
  return (
    <ToastProvider>
      <main className="mx-auto flex max-w-300 flex-col gap-10 px-4 py-8 tablet:px-10">
        <header className="flex flex-col gap-5">
          <div className="surface-glass flex h-14 items-center rounded-pill px-6">
            <Logo />
          </div>
          <h1 className="text-screen leading-none font-bold tracking-tight">Komponenty</h1>
        </header>
        <ContentSection />
        <ControlsSection />
        <StatesSection />
      </main>
    </ToastProvider>
  );
}
