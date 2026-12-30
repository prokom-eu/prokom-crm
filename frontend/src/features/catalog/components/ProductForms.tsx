"use client";

import { Plus } from "lucide-react";
import { useRouter } from "next/navigation";

import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { companyToday } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addPrice, addProduct, changeProduct, type Product, type PurchasePrice } from "../api";
import { amountToApi } from "../lib/priceList";
import { productAddress, SOURCES } from "../lib/products";
import { productTexts } from "../productTexts";
import { ProductFields, readProduct } from "./ProductFields";

const { add, change, newPrice, fields } = productTexts;

export function AddProduct() {
  const router = useRouter();
  return (
    <FormDialog
      title={add.title}
      submit={add.submit}
      done={add.done}
      refreshes={queryKeys.catalog}
      item={null}
      save={(read, key) => addProduct(readProduct(read), key)}
      onSaved={(_read, { id }) => {
        // why: na liście z setkami pozycji nowy produkt trudno znaleźć, a zwykle brakuje mu ceny.
        router.push(productAddress(id));
      }}
      trigger={
        <Button>
          <Plus aria-hidden className="size-4.5" />
          {add.open}
        </Button>
      }
    >
      {(mistake) => <ProductFields mistake={mistake} />}
    </FormDialog>
  );
}

export function ChangeProduct({ product }: { product: Product }) {
  return (
    <FormDialog
      title={change.title}
      submit={change.submit}
      done={change.done}
      refreshes={queryKeys.catalog}
      item={product}
      // why: PUT zapisuje całość, więc parametry, których tu nie ma, wracają takie, jakie były.
      save={(read, _key, { id, version, parameters }) =>
        changeProduct(id, { version, product: { ...readProduct(read), parameters } })
      }
      trigger={<Button tone="neutral">{change.open}</Button>}
    >
      {(mistake, opened) => (
        <ProductFields product={opened} mistake={(name) => mistake(`product.${name}`)} />
      )}
    </FormDialog>
  );
}

const SOURCE_CHOICES = (Object.entries(SOURCES) as [PurchasePrice["source"], string][]).map(
  ([value, label]) => ({ value, label }),
);

export function NewPrice({ productId }: { productId: string }) {
  return (
    <FormDialog
      title={newPrice.title}
      submit={newPrice.submit}
      done={newPrice.done}
      refreshes={queryKeys.catalog}
      item={productId}
      save={(read, key, id) =>
        addPrice(
          id,
          {
            net: amountToApi(read("net")),
            supplier: read("supplier"),
            source: read("source") as PurchasePrice["source"],
            valid_from: read("valid_from"),
            valid_to: read("valid_to") || null,
          },
          key,
        )
      }
      trigger={<Button>{newPrice.open}</Button>}
    >
      {(mistake) => (
        <>
          <Field
            label={fields.net}
            name="net"
            inputMode="decimal"
            required
            error={mistake("net")}
          />
          <Field
            label={fields.supplier}
            name="supplier"
            maxLength={100}
            error={mistake("supplier")}
          />
          <ChoiceField
            label={fields.source}
            name="source"
            options={SOURCE_CHOICES}
            start="MANUAL"
          />
          <Field
            label={fields.from}
            name="valid_from"
            type="date"
            required
            defaultValue={companyToday()}
            error={mistake("valid_from")}
          />
          <Field label={fields.to} name="valid_to" type="date" error={mistake("valid_to")} />
        </>
      )}
    </FormDialog>
  );
}
