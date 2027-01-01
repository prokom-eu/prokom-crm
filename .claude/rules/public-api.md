---
paths:
  - "backend/**/api/public*.py"
  - "backend/apps/portal/**"
  - "frontend/src/app/(strefa)/**"
  - "frontend/src/features/strefa/**"
---

# Reguły wszystkiego, co widzi klient

Dotyczy Strefy Biznes, Strefy Klienta, oferty z linku, PDF i maili do klienta.

- Klient nigdy nie widzi: ceny zakupu, zysku, marży, narzutu, nazwy hurtowni, notatek wewnętrznych, haseł, danych innego klienta, nazwisk pracowników innych niż opiekun i osoba jadąca.
- Serializery publiczne są w `api/public_serializers.py` i wymieniają pola jawnie (`fields = [...]`, nigdy `__all__` ani `exclude`).
- Każdy publiczny endpoint ma test z listą zakazanych pól i test „klient A nie odczyta zasobu klienta B”, także po zgadnięciu identyfikatora.
- Publiczne identyfikatory to losowe tokeny, nie kolejne numery.
- Link do oferty: token jednorazowo generowany, z datą wygaśnięcia, bez danych firmy dla osoby bez linku. Kod QR na urządzeniu bez konta pozwala tylko wysłać zgłoszenie.
- Konta klientów to osobny model, osobna sesja i osobne uprawnienia. Żadnego wspólnego kodu logowania z panelem.
- Słowa: „działa” tylko o sprzęcie objętym nadzorem, w innym razie „bez zgłoszeń”. „Przekazane” to nie „załatwione”. Pokazujemy tylko potwierdzoną cenę i termin.
- Zmiana w tym obszarze zawsze przechodzi przez subagenta `security-reviewer` przed PR.
- Zmiana kształtu publicznego API, tekstów zgód, regulaminu albo zakresu danych widocznych dla klienta: lista „stop”.
