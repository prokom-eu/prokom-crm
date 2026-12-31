import "../globals.css";

import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import { htmlAttributes } from "@/features/appearance/lib/htmlAttributes";
import { USUAL_LOOK } from "@/features/appearance/lib/preferences";
import { readPreferences } from "@/features/appearance/server";

import { geist } from "@/shared/ui/font";
import { Providers } from "../providers";

export const metadata: Metadata = {
  title: "PRO-KOM System",
  // why: system jest dla zespołu i klientów firmy, a nie dla wyszukiwarek.
  robots: { index: false, follow: false },
  // Panel na ekranie telefonu, bez paska przeglądarki. Strefa klienta go nie ma.
  manifest: "/panel.webmanifest",
  appleWebApp: { capable: true, title: "PRO-KOM" },
};

// Treść pod wycięcie ekranu telefonu; marginesy daje powłoka (docs/17-wyglad.md §4).
export const viewport: Viewport = { viewportFit: "cover" };

export default async function RootLayout({ children }: { children: ReactNode }) {
  // why: serwer wpisuje wygląd w pierwszą odpowiedź, więc strona nie mruga przy wejściu.
  const preferences = await readPreferences();
  return (
    <html lang="pl" className={geist.variable} {...htmlAttributes(preferences ?? USUAL_LOOK)}>
      <body className="surface-page min-h-dvh">
        <Providers preferences={preferences}>{children}</Providers>
      </body>
    </html>
  );
}
