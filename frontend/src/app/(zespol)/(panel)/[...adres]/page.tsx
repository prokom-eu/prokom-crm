import { notFound } from "next/navigation";

/** Adres, którego nie ma żaden ekran: komunikat w ramie panelu, a nie goła strona błędu. */
export default function UnknownPage() {
  notFound();
}
