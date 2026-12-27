#!/usr/bin/env node
// Wymagane sprawdzenie `zgoda`: czerwone, dopóki PR z listy „stop” nie ma etykiety zgoda-krystiana.
//   LABELS='["etykieta"]' node scripts/zgoda.mjs <commit PR>
// Uruchamia je .github/workflows/zgoda.yml w wersji z main, więc PR nie może go sobie zmienić.
// Zasada bezpieczeństwa: przy każdej wątpliwości albo błędzie wynik jest czerwony.
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { classify, OK, waitsForConsent } from "./lib/klasyfikacja.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const head = process.argv[2];

try {
  const labels = JSON.parse(process.env.LABELS ?? "");
  if (!Array.isArray(labels)) throw new Error("etykiety nie są listą");
  if (!head) throw new Error("brak commita PR");
  const result = classify({ root: ROOT, head });
  if (waitsForConsent(result, labels)) {
    console.log(`Ten PR czeka na etykietę ${OK}. To nie jest błąd do naprawienia.`);
    for (const reason of result.reasons) console.log(`  - ${reason.replace(/[\r\n]+/g, " ")}`);
    process.exitCode = 1;
  } else {
    console.log(result.decision === "stop" ? "PR z listy „stop” ma zgodę." : "PR nie wymaga zgody.");
  }
} catch (error) {
  console.log(`Nie udało się sprawdzić zgody, więc PR czeka (${String(error.message).split("\n")[0]}).`);
  process.exitCode = 1;
}
