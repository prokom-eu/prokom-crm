import { COMPANY_PHONE } from "@/shared/company";

export const texts = {
  title: "Strefa Klienta",
  heading: "Szykujemy to miejsce dla Ciebie",
  text: `Zobaczysz tu swoje sprawy, oferty i sprzęt. Do tego czasu zadzwoń: ${COMPANY_PHONE}.`,
  call: "Zadzwoń",
  phone: `tel:+48${COMPANY_PHONE.replaceAll(/\s/g, "")}`,
};
