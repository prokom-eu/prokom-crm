import { notFound } from "next/navigation";
import { connection } from "next/server";

import { UiPreview } from "@/features/ui-preview/components/UiPreview";

/** Wszystkie komponenty na jednej stronie, do pracy, testów i zrzutów. Na serwerze firmy: 404. */
export default async function PreviewPage() {
  // why: zmienna ma być czytana przy żądaniu, a nie zapieczona przy budowaniu.
  await connection();
  const isEnabled = process.env.NODE_ENV === "development" || process.env.UI_PREVIEW === "1";
  if (!isEnabled) notFound();
  return <UiPreview />;
}
