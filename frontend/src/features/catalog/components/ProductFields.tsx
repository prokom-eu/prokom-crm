import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { Field } from "@/shared/ui/Field";

import type { Product } from "../api";
import { VAT_CODES, vatLabel } from "../lib/products";
import { productTexts } from "../productTexts";

const { fields } = productTexts;

export const readProduct = (read: Read) => ({
  name: read("name"),
  brand: read("brand"),
  maker_symbol: read("maker_symbol"),
  ean: read("ean"),
  category: read("category"),
  unit: read("unit"),
  vat_rate: read("vat_rate"),
});

const LINES_OF_TEXT = [
  { name: "brand", label: fields.brand, maxLength: 100 },
  { name: "maker_symbol", label: fields.symbol, maxLength: 100 },
  { name: "ean", label: fields.ean, maxLength: 40, hint: fields.eanHint, inputMode: "numeric" },
  { name: "category", label: fields.category, maxLength: 100 },
] as const;

export function ProductFields({ product, mistake }: { product?: Product; mistake: Mistake }) {
  return (
    <>
      <Field
        label={fields.name}
        name="name"
        maxLength={300}
        required
        defaultValue={product?.name}
        error={mistake("name")}
      />
      {LINES_OF_TEXT.map((field) => (
        <Field
          key={field.name}
          {...field}
          defaultValue={product?.[field.name]}
          error={mistake(field.name)}
        />
      ))}
      <Field
        label={fields.unit}
        name="unit"
        maxLength={20}
        required
        defaultValue={product?.unit ?? "szt."}
        error={mistake("unit")}
      />
      <ChoiceField
        label={fields.vat}
        name="vat_rate"
        options={VAT_CODES.map((value) => ({ value, label: vatLabel(value) }))}
        start={product?.vat_rate ?? "23"}
      />
    </>
  );
}
