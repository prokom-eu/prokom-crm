import { render } from "@testing-library/react";

import { Providers } from "@/app/providers";
import { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

import { PriceListScreen } from "../components/PriceListScreen";

export const TRAVEL = {
  id: "s1",
  version: 3,
  name: "Dojazd do klienta",
  description: "Rabka i okolice",
  line: null,
  unit: "wyjazd",
  vat_rate: "8",
  net: "60.00",
  cost_net: "24.00",
  minutes: 30,
  is_example: false,
  valid_from: "2027-01-14",
};
export const CAMERA = {
  ...TRAVEL,
  id: "s2",
  name: "Montaż kamery",
  description: "",
  line: "INSTALACJE",
  unit: "punkt",
  net: "1290.50",
  cost_net: "118.00",
  minutes: 90,
};
export const OWNER = ["catalog.view", "catalog.view_cost", "catalog.set_rates"];

export function openPriceList(
  services: object[],
  { permissions = OWNER, ...answers }: { permissions?: string[] } & Record<string, unknown> = {},
) {
  const api = fakeApi({
    "GET auth/me": { ...ME, permissions },
    "GET catalog/services": { services },
    "GET catalog/bundles": { bundles: [] },
    ...(answers as Parameters<typeof fakeApi>[0]),
  });
  render(
    <Providers>
      <PriceListScreen />
    </Providers>,
  );
  return api;
}
