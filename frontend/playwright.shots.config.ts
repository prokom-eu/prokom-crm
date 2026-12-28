import { defineConfig } from "@playwright/test";

import base from "./playwright.config";

/** Zrzuty ekranów do porównania z planszami (docs/17-wyglad.md §6). Wynik zostaje lokalnie. */
export default defineConfig(base, {
  testDir: "./shots",
  outputDir: "test-results/shots-run",
});
