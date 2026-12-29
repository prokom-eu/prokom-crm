import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import { defineConfig, globalIgnores } from "eslint/config";
import jsxA11y from "eslint-plugin-jsx-a11y";
import tseslint from "typescript-eslint";

import { panelPages, portalZone, sharedZone } from "./eslint/zones.mjs";
import noRawDesignValues from "./eslint/no-raw-design-values.mjs";

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  ...tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
  },
  {
    // why: pluginy jsx-a11y i import rejestruje już eslint-config-next; tu tylko włączamy reguły.
    rules: {
      ...jsxA11y.flatConfigs.recommended.rules,
      "import/no-cycle": "error",
      "max-lines": ["error", { max: 150, skipBlankLines: true, skipComments: true }],
      "no-console": "error",
    },
  },
  {
    // Wygląd tylko z tokenów (docs/17-wyglad.md §2). Arkusze CSS sprawdza test tej reguły.
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/**/__tests__/**"],
    plugins: { design: { rules: { "no-raw-values": noRawDesignValues } } },
    rules: { "design/no-raw-values": "error" },
  },
  portalZone,
  sharedZone,
  panelPages,
  {
    files: ["**/*.{js,mjs,cjs}"],
    extends: [tseslint.configs.disableTypeChecked],
  },
  globalIgnores([
    ".next/**",
    "coverage/**",
    "playwright-report/**",
    "test-results/**",
    "next-env.d.ts",
    "src/shared/api/schema.d.ts",
  ]),
]);
