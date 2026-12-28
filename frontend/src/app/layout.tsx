import "./globals.css";

import type { Metadata } from "next";
import localFont from "next/font/local";
import type { ReactNode } from "react";

import { htmlAttributes } from "@/features/appearance/lib/htmlAttributes";
import { USUAL_LOOK } from "@/features/appearance/lib/preferences";
import { readPreferences } from "@/features/appearance/server";

import { Providers } from "./providers";

// Krój z naszego serwera, nie z cudzego (docs/17-wyglad.md §1).
const geist = localFont({
  src: "../shared/ui/fonts/Geist-Variable.woff2",
  variable: "--font-geist",
  weight: "100 900",
});

export const metadata: Metadata = {
  title: "PRO-KOM System",
  // why: system jest dla zespołu i klientów firmy, a nie dla wyszukiwarek.
  robots: { index: false, follow: false },
};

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
