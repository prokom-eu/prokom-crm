import { COMPANY_PHONE as PHONE } from "@/shared/company";

export const texts = {
  unavailable: {
    title: "System nie odpowiada",
    text: `Spróbuj za chwilę. Jeśli to nie minie, zadzwoń: ${PHONE}.`,
    retry: "Spróbuj ponownie",
  },
  trouble: `Kłopot z wejściem? Zadzwoń: ${PHONE}`,
  password: {
    title: "PRO-KOM System",
    lead: "Wejście dla zespołu, zawsze w dwóch krokach.",
    email: "E-mail firmowy",
    password: "Hasło", // pragma: allowlist secret
    show: "Pokaż hasło",
    hide: "Ukryj hasło",
    submit: "Dalej",
  },
  code: {
    title: "Kod z aplikacji",
    lead: "Otwórz aplikację z kodami w telefonie.",
    label: "Sześć cyfr z telefonu",
    submit: "Wejdź do systemu",
    or: "albo",
    passkey: "Klucz dostępu",
    useRecovery: "Nie mam telefonu, mam kod zapasowy",
    usePhone: "Mam telefon, wpiszę kod z aplikacji",
    recoveryLabel: "Kod zapasowy",
    recoveryHint: "Każdy kod zapasowy działa raz.",
    back: "Wróć",
  },
  enrollment: {
    title: "Włącz telefon",
    lead: "Zeskanuj kod aplikacją z kodami, np. Google Authenticator. Zrobisz to tylko raz.",
    qr: "Kod QR dla aplikacji z kodami",
    byHand: "Nie możesz zeskanować? Wpisz ten klucz w aplikacji:",
    loading: "Przygotowuję kod",
    submit: "Włącz telefon",
  },
  recovery: {
    title: "Kody zapasowe",
    lead: "Wpuszczą Cię, gdy zgubisz telefon. Każdy działa raz. Zapisz je teraz, bo drugi raz ich nie pokażemy.",
    list: "Kody zapasowe",
    copy: "Skopiuj kody",
    copied: "Skopiowane",
    notCopied: "Przeglądarka nie pozwoliła skopiować. Przepisz je albo wydrukuj.",
    enter: "Mam je zapisane, wejdź do systemu",
  },
  notice: {
    sessionEnded: "Sesja się skończyła. Zaloguj się, a wrócisz tam, gdzie byłeś.",
    stepExpired: "Minęło 10 minut od podania hasła. Podaj je jeszcze raz.",
  },
  confirmation: {
    title: "Potwierdź, że to Ty",
    text: "Zmieniasz zabezpieczenia konta, więc pytamy jeszcze raz.",
    submit: "Potwierdź",
  },
  advice: {
    credentials: "Adres albo hasło się nie zgadza.",
    fields: "Tego nie da się przyjąć. Sprawdź, co jest wpisane, i popraw.",
    code: "Ten kod nie pasuje. Poczekaj na następny i spróbuj jeszcze raz.",
    recoveryCode: "Ten kod nie pasuje albo był już użyty.",
    passkey: "Nie potwierdzono kluczem. Spróbuj jeszcze raz albo wpisz kod.",
    passkeyUnsupported: "Ta przeglądarka nie obsługuje kluczy dostępu. Wpisz kod.",
    offline: "Brak połączenia. Sprawdź internet i spróbuj jeszcze raz.",
    broken: "Coś nie zadziałało po naszej stronie. Spróbuj za chwilę.",
    tooMany: (minutes: number) =>
      minutes > 1
        ? `Za dużo prób. Spróbuj za ${String(minutes)} ${minutes < 5 ? "minuty" : "minut"}.`
        : "Za dużo prób. Spróbuj za minutę.",
  },
  side: {
    title: "Dzień zaczyna się od jednego ekranu",
    text: "Po zalogowaniu każdy widzi swoje stanowisko: montaż, warsztat, sklep, biuro albo całą firmę.",
    places: {
      installation: { title: "Montaż", detail: "trasa, zdjęcia, protokół" },
      workshop: { title: "Warsztat", detail: "naprawy i części" },
      shop: { title: "Sklep", detail: "braki, odbiory, zamówienia" },
    },
  },
} as const;
