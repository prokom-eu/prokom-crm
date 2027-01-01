import { Phone } from "lucide-react";

import { COMPANY_PHONE } from "@/shared/company";
import { formatPhone, phoneLink } from "@/shared/format";
import { Button } from "@/shared/ui/Button";

import { texts } from "../texts";

/** Telefon firmy z ustawień, a gdy go tam nie ma, ten stały. */
export function CallButton({ phone }: { phone: string }) {
  const number = phone || COMPANY_PHONE;
  return (
    <Button asChild>
      <a href={phoneLink(number)}>
        <Phone aria-hidden className="size-5 shrink-0" />
        {texts.call(formatPhone(number))}
      </a>
    </Button>
  );
}
