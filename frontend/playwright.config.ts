import { defineConfig, devices } from "@playwright/test";

import { worktreePorts } from "./e2e/ports";

const ports = worktreePorts(__dirname);
// why: `localhost`, bo klucz dostępu działa tylko na adresie z nazwą, a nie z numerem.
const webUrl = `http://localhost:${String(ports.web)}`;
const apiUrl = `http://127.0.0.1:${String(ports.api)}`;

export default defineConfig({
  testDir: "./e2e",
  // why: Playwright czyści ten katalog na starcie, a obok leżą zrzuty z `make shots`.
  outputDir: "test-results/e2e",
  forbidOnly: Boolean(process.env.CI),
  // Test niestabilny naprawiamy, nie ponawiamy do skutku (docs/11 §5).
  retries: 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { baseURL: webUrl, locale: "pl-PL", trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: `uv run python manage.py runserver 127.0.0.1:${String(ports.api)} --noreload`,
      cwd: "../backend",
      url: `${apiUrl}/api/v1/health`,
      // why: API przyjmuje zmiany tylko ze strony, którą zna (ochrona przed podrobionym żądaniem).
      env: { PANEL_ORIGIN: webUrl },
      timeout: 60_000,
    },
    {
      command: `pnpm build && pnpm start -H 127.0.0.1 -p ${String(ports.web)}`,
      url: webUrl,
      // Strona komponentów istnieje tylko tam, gdzie ją włączymy (docs/17-wyglad.md §5).
      env: { API_ORIGIN: apiUrl, UI_PREVIEW: "1" },
      timeout: 180_000,
    },
  ],
});
