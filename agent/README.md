# Program w firmie

Mała usługa na komputerze w firmie. Czyta dane z innych programów i wysyła je paczkami do CRM. Niczego w nich nie zmienia. Zasady: [docs/08-integracje.md](../docs/08-integracje.md) §2.

Na razie zamiast Subiekta czyta trzech zmyślonych klientów (`FakeSubiekt`). Prawdziwy odczyt dojdzie po próbie 0.8.

## Uruchomienie

1. Obok programu utwórz plik `agent.toml` (Git go pomija):

   ```toml
   crm = "https://adres-crm"
   token = "token tego komputera"
   data = "data"
   ```

2. `uv run python -m prokom_agent agent.toml` działa, aż ktoś go zatrzyma. Opcja `--once` robi jedną rundę, a `--put-back` wysyła jeszcze raz paczki odrzucone wcześniej przez CRM.

Dziennik zawiera liczby i nazwy błędów, nigdy treść rekordów ani token.

## Sprawdzenie

`make check-agent`
