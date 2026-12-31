import type { CardData } from "@/features/customers/api";
import { KIND_CHOICES } from "@/features/customers/lib/customers";
import { texts as customers } from "@/features/customers/texts";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import { formatPhone } from "@/shared/format";
import { Field } from "@/shared/ui/Field";

import type { Draft } from "../api";
import type { Written } from "../hooks/useWritten";
import { texts } from "../texts";

const { fields } = customers;

interface Props {
  draft: Draft;
  /** Gdzie w odpowiedzi serwera są uwagi do tych pól. */
  at: string;
  written: Written;
  mistake: Mistake;
}

/** Nowa karta z tego, co system rozpoznał w szkicu. Reszta danych dojdzie na karcie klienta. */
export function NewCustomerFields({ draft, at, written, mistake }: Props) {
  const kind = written.of("customer_kind", "COMPANY") as CardData["kind"];
  const [phone = ""] = draft.phones;
  const [nip = ""] = draft.nips;
  return (
    <>
      <ChoiceField
        label={fields.kind}
        name="customer_kind"
        options={KIND_CHOICES}
        start={kind}
        onChange={(value) => {
          written.keep("customer_kind", value);
        }}
      />
      <Field
        label={kind === "PERSON" ? fields.personName : fields.name}
        name="name"
        defaultValue={written.of("name")}
        maxLength={300}
        required
        error={mistake(`${at}.name`)}
      />
      {kind !== "PERSON" && (
        <Field
          label={fields.nip}
          name="nip"
          inputMode="numeric"
          maxLength={40}
          defaultValue={written.of("nip", nip)}
          hint={nip && texts.finish.check}
          error={mistake(`${at}.nip`)}
        />
      )}
      <Field
        label={fields.firstName}
        name="first_name"
        maxLength={100}
        defaultValue={written.of("first_name")}
      />
      <Field
        label={fields.lastName}
        name="last_name"
        maxLength={100}
        defaultValue={written.of("last_name")}
      />
      <Field
        label={fields.phone}
        name="phone"
        type="tel"
        maxLength={40}
        defaultValue={written.of("phone", formatPhone(phone))}
        hint={phone && texts.finish.check}
        error={mistake(`${at}.phone`)}
      />
      <Field
        label={fields.email}
        name="email"
        type="email"
        defaultValue={written.of("email")}
        maxLength={254}
        error={mistake(`${at}.email`)}
      />
    </>
  );
}
