import { COMPANY_PHONE } from "@/shared/company";
import { phoneLink } from "@/shared/format";

export const texts = {
  title: "Strefa Klienta",
  heading: "Szykujemy to miejsce dla Ciebie",
  text: `Zobaczysz tu swoje sprawy, oferty i sprzęt. Do tego czasu zadzwoń: ${COMPANY_PHONE}.`,
  call: "Zadzwoń",
  phone: phoneLink(COMPANY_PHONE),
};
