import { redirect } from "next/navigation";

/** Nieznany adres Strefy wraca na jej początek, a nie do logowania pracowników. */
export default function UnknownPortalPage() {
  redirect("/strefa");
}
