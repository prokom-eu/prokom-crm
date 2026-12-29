# Program w firmie

Mała usługa na komputerze w firmie. Czyta dane z innych programów i wysyła je paczkami do CRM. Niczego w nich nie zmienia. Zasady: [docs/08-integracje.md](../docs/08-integracje.md) §2.

Na razie nie ma prawdziwego źródła. Opcja `--practice` wysyła trzech zmyślonych klientów (`FakeSubiekt`). Prawdziwy odczyt dojdzie po próbie 0.8.

## Uruchomienie

1. Poza repozytorium utwórz plik `agent.toml`, czytelny tylko dla konta, które uruchamia program:

   ```toml
   crm = "https://adres-crm"
   token = "token tego komputera"
   data = 'C:\ścieżka\dane'
   ```

   Ścieżka w apostrofach: w cudzysłowie `\` ma w tym formacie inne znaczenie.

2. `uv run python -m prokom_agent --practice C:\ścieżka\agent.toml` działa, aż ktoś go zatrzyma. Opcja `--once` robi jedną rundę. `--put-back` przywraca paczki odrzucone wcześniej przez CRM i kończy; można jej użyć, gdy program działa. Druga kopia programu na tym samym folderze nie wystartuje.

Folder `data` trzyma paczki, które jeszcze nie doszły, więc komputer musi mieć szyfrowany dysk (BitLocker).

Dziennik zawiera liczby i nazwy błędów, nigdy treść rekordów ani token.

## Sprawdzenie

`make check-agent`
