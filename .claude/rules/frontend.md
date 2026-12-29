---
paths:
  - "frontend/**/*.{ts,tsx,css}"
---

# Reguły frontendu (Next.js / TypeScript)

- TypeScript strict, `noUncheckedIndexedAccess`. Zakaz `any` (użyj `unknown` i zawężania).
- Struktura: `src/app/(zespol)/(panel)/…` i `src/app/(strefa)/…` to cienkie strony → `src/features/<funkcja>/{components,hooks,lib,api.ts,__tests__}` → `src/shared/`.
- Kod `(strefa)` nie importuje niczego z funkcji panelu, które dotykają danych wewnętrznych. Pilnuje tego reguła ESLint `zones/only-from`.
- Frontend **nie liczy pieniędzy**. Sumy, VAT, zysk i progi przychodzą z API. Dozwolone jest tylko formatowanie przez `src/shared/format.ts` (`Intl`, `pl-PL`: „1 849,00 zł”, „pt 10.10.2026”).
- Dane z API wyłącznie przez wygenerowanego klienta (`pnpm gen:api`) i TanStack Query. Klucze w `queryKeys.ts`. Wygenerowanych plików nie commitujemy.
- Zapis optymistyczny tylko dla czynności odwracalnych (status, przypisanie, notatka). Pieniądze i wysyłka czekają na odpowiedź serwera.
- Formularze: react-hook-form + zod. Komunikat błędu mówi, co poprawić.
- Wygląd według `docs/17-wyglad.md`: tokeny kolorów i kroje z jednego pliku, komponenty z `src/shared/ui`. Żadnych kolorów wpisanych ręcznie w komponencie.
- Jedna karta główna (`hero`) na ekran. Szkło tylko w warstwie nawigacji. Kolor stanu zawsze z ikoną albo słowem.
- Osobiste ustawienia czytaj z konta i wpisuj na serwerze jako atrybuty `<html>`; nie w `localStorage`.
- Menu i pasek pokazują tylko to, co zwróciło API. Ukrycie na ekranie nie jest zabezpieczeniem.
- Plansze z `prywatne/ekrany/premium/` to wzór układu i zachowania. Nie kopiuj z nich kodu ani nie wkładaj ich do repozytorium.
- Ruch: tylko po działaniu człowieka, 100–180 ms, z obsługą `prefers-reduced-motion`.
- Dostępność: etykiety, widoczny fokus, obsługa klawiatury, cel dotyku co najmniej 44 px, kontrast AA.
- Teksty po polsku, prostym językiem, bez żargonu. Przycisk mówi, co się stanie („Wyślij ofertę”, nie „Zatwierdź”).
- Komponent powyżej 150 linii podziel. Bez `console.log` w commitach.
- Po zmianie ekranu: uruchom aplikację, zrób zrzut na szerokości 1440 i 390, w trybie jasnym i ciemnym, porównaj z planszą z `docs/17-wyglad.md` §7 i wypisz różnice w PR.
