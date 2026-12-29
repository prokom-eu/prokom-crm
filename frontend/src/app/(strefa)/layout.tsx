import "../globals.css";

import type { Metadata, Viewport } from "next";
import { connection } from "next/server";
import type { ReactNode } from "react";

import { geist } from "@/shared/ui/font";

export const metadata: Metadata = {
  title: "Strefa Klienta · PRO-KOM",
  robots: { index: false, follow: false },
};
export const viewport: Viewport = { viewportFit: "cover" };

/** Osobna strona główna: klient nie dostaje ani kodu panelu, ani ustawień pracownika. */
export default async function PortalLayout({ children }: { children: ReactNode }) {
  // why: strona złożona przy budowie nie zna jednorazowego kodu z CSP, więc jej skrypty nie ruszą.
  await connection();
  return (
    <html lang="pl" data-brand="client" className={geist.variable}>
      <body className="surface-page min-h-dvh">{children}</body>
    </html>
  );
}
