import "../globals.css";

import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import { geist } from "../font";

export const metadata: Metadata = {
  title: "Strefa Klienta · PRO-KOM",
  robots: { index: false, follow: false },
};
export const viewport: Viewport = { viewportFit: "cover" };

/** Osobna strona główna: klient nie dostaje ani kodu panelu, ani ustawień pracownika. */
export default function PortalLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pl" data-brand="client" className={geist.variable}>
      <body className="surface-page min-h-dvh">{children}</body>
    </html>
  );
}
