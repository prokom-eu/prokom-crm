---
paths:
  - "frontend/**/*.{ts,tsx,css}"
---

# Reguły frontendu (Next.js / TypeScript)

- TypeScript strict, `noUncheckedIndexedAccess`. Zakaz `any` (użyj `unknown` i zawężania).
- Struktura: `src/app/(panel)/…` i `src/app/(strefa)/…` to cienkie strony → `src/features/<funkcja>/{components,hooks,lib,api.ts,__tests__}` → `src/shared/`.
- Kod `(strefa)` nie importuje niczego z funkcji panelu, które dotykają danych wewnętrznych. Pilnuje tego reguła ESLint `no-restricted-imports`.
- Frontend **nie liczy pieniędzy**. Sumy, VAT, zysk i progi przychodzą z API. Dozwolone jest tylko formatowanie przez `src/shared/format.ts` (`Intl`, `pl-PL`: „1 849,00 zł”, „pt 10.10.2026”).
- Dane z API wyłącznie przez wygenerowanego klienta (`pnpm gen:api`) i TanStack Query. Klucze w `queryKeys.ts`. Wygenerowanych plików nie commitujemy.
- Zapis optymistyczny tylko dla czynności odwracalnych (status, przypisanie, notatka). Pieniądze i wysyłka czekają na odpowiedź serwera.
- Formularze: react-hook-form + zod. Komunikat błędu mówi, co poprawić.
- Wygląd według `docs/17-gran-ui.md`: tokeny kolorów i kroje z jednego pliku, komponenty z `src/shared/ui`. Żadnych kolorów wpisanych ręcznie w komponencie.
- Grań (kreska ze szczytami) to jeden komponent `src/shared/gran`. Wysokość zawsze z danych, zawsze ze słowami, zawsze z równorzędnym widokiem listy.
- Ruch: tylko po działaniu człowieka, do 0,8 s, z obsługą `prefers-reduced-motion`.
- Dostępność: etykiety, widoczny fokus, obsługa klawiatury, cel dotyku co najmniej 44 px, kontrast AA.
- Teksty po polsku, prostym językiem, bez żargonu. Przycisk mówi, co się stanie („Wyślij ofertę”, nie „Zatwierdź”).
- Komponent powyżej 150 linii podziel. Bez `console.log` w commitach.
- Po zmianie ekranu: uruchom aplikację, zrób zrzut na szerokości 1440 i 390, porównaj z `prywatne/ekrany/` i wypisz różnice w PR.
