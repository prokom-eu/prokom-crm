# ADR 0012: Bezpieczeństwo według OWASP ASVS 5.0, od kroku 0.1

**Status:** obowiązuje · **Data:** 2026-12-27 · **Decyzja:** Krystian Potaczek

## Kontekst

System będzie trzymał dane klientów, marże, pocztę i czas pracy. „Najwyższy poziom bezpieczeństwa” bez normy nie daje się sprawdzić. Potrzebujemy listy wymagań, z której wynika test.

## Decyzja

1. Normą jest OWASP ASVS 5.0.0, **poziom 2 dla całego systemu**. W logowaniu, sesjach, uprawnieniach i wyjściach dla klienta bierzemy także wymagania poziomu 3, które da się spełnić w tej skali.
2. OWASP Top 10:2025 to lista kontrolna recenzji.
3. Zabezpieczenie powstaje w tym samym kroku co funkcja. Nie ma etapu „zabezpieczymy później”.
4. Każde zabezpieczenie ma test, który próbuje je obejść (`docs/21-bezpieczenstwo-od-startu.md` §4).
5. Każdy PR z kodem przechodzi przez `security-reviewer`.
6. Zgodności nie ogłaszamy sami. Ocenia ją zewnętrzny test przed falą 2 i przed otwarciem Strefy.

## Konsekwencje

- Kroki 0.1, 0.3, 0.4, 0.6, 0.7, 0.15 i 1.20 mają dodatkowe kryteria, więc trwają dłużej.
- Część sprawdzeń GitHuba jest bezpłatna tylko w publicznym repozytorium. Przed przełączeniem na prywatne zastępujemy je narzędziami w CI (`docs/21` §5).

## Alternatywy odrzucone

- Poziom 3 w całości: przeznaczony dla systemów o najwyższej wartości, w tej skali koszt przewyższa zysk.
- Audyt dopiero na końcu: błąd w modelu uprawnień wykryty po fali 1 oznacza przepisywanie klocków.
