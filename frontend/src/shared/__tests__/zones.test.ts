import { ESLint, Linter } from "eslint";
import { describe, expect, it } from "vitest";

import { panelPages, portalZone, sharedZone } from "../../../eslint/zones.mjs";

const EVERYTHING = { files: ["**/*.ts", "**/*.tsx"] };

function isAllowed(source: string, file: string, code = `import x from "${source}";`) {
  return (
    new Linter().verify(code, [EVERYTHING, portalZone, sharedZone, panelPages], file).length === 0
  );
}
const PAGE = "src/app/(strefa)/strefa/page.tsx";
const COMPONENT = "src/features/strefa/components/PortalStart.tsx";

describe("Strefa klientów nie sięga do panelu", () => {
  it.each([
    ["@/features/auth/api", PAGE],
    ["@/features/auth/api", COMPONENT],
    ["../../../features/menu/hooks/useMenu", PAGE],
    // Zapis względny nie wspomina o `features`, a prowadzi do panelu.
    ["../../menu/hooks/useMenu", COMPONENT],
    ["@/app/(zespol)/(panel)/layout", PAGE],
    ["../../(zespol)/(wejscie)/logowanie/page", PAGE],
    ["@/app/providers", PAGE],
    ["@/shared/api/server", PAGE],
    // Inny zapis tego samego miejsca.
    ["@/shared/../features/auth/api", PAGE],
    ["@/shared/api/./server", PAGE],
    ["@/shared/api/server.ts", PAGE],
    ["@/shared/../features/auth/api", "src/shared/ui/Button.tsx"],
    ["@/features/auth/api", "src/features/strefa/lib/old.js"],
  ])("odrzuca %s", (source, file) => {
    expect(isAllowed(source, file)).toBe(false);
  });

  it("odrzuca także import w trakcie działania i przekazanie dalej", () => {
    expect(isAllowed("", PAGE, `const x = import("@/features/auth/api");`)).toBe(false);
    expect(isAllowed("", PAGE, "const x = import(`@/features/auth/api`);")).toBe(false);
    expect(isAllowed("", PAGE, `const x = import("@/fea" + "tures/auth/api");`)).toBe(false);
    expect(isAllowed("", PAGE, `export { x } from "@/features/auth/api";`)).toBe(false);
    expect(isAllowed("", PAGE, `export * from "@/features/auth/api";`)).toBe(false);
  });

  it.each([
    ["@/features/strefa/components/PortalStart", PAGE],
    ["../texts", COMPONENT],
    ["@/shared/ui/Button", COMPONENT],
    ["@/shared/ui/font", PAGE],
    ["../../globals.css", PAGE],
    ["react", PAGE],
  ])("przepuszcza %s", (source, file) => {
    expect(isAllowed(source, file)).toBe(true);
  });

  it("nie dostanie panelu okrężną drogą przez src/shared", () => {
    expect(isAllowed("@/features/auth/api", "src/shared/ui/Button.tsx")).toBe(false);
    expect(isAllowed("./Card", "src/shared/ui/Button.tsx")).toBe(true);
  });

  it("strona panelu nie czyta danych na serwerze, bo układ z logowaniem da się pominąć", () => {
    const page = "src/app/(zespol)/(panel)/konto/page.tsx";
    expect(isAllowed("@/shared/api/server", page)).toBe(false);
    expect(isAllowed("@/features/auth/server", page)).toBe(false);
    expect(isAllowed("@/features/account/components/AccountScreen", page)).toBe(true);
  });

  it("reszty panelu nie ogranicza", () => {
    expect(isAllowed("@/features/auth/api", "src/app/(zespol)/(panel)/layout.tsx")).toBe(true);
  });

  it.each([PAGE, COMPONENT, "src/shared/ui/Button.tsx", "src/app/(zespol)/(panel)/konto/page.tsx"])(
    "obowiązuje w prawdziwej konfiguracji: %s",
    async (file) => {
      const config = (await new ESLint().calculateConfigForFile(file)) as Linter.Config;

      expect(config.rules?.["zones/only-from"]).toEqual([2, expect.anything()]);
    },
  );
});
