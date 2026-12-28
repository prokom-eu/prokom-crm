import "./globals.css";

import type { Metadata } from "next";
import localFont from "next/font/local";
import type { ReactNode } from "react";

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

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pl" className={geist.variable}>
      <body className="surface-page min-h-dvh">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
