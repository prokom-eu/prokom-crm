"""Processes of the four lines and reasons, from docs/06 §2. From now on they are data."""

from django.db import migrations

NIP = ("HAS_NIP", "Dodaj NIP klienta")
NEED = ("HAS_NEED", "Opisz, czego klient potrzebuje")
PHOTOS = ("HAS_SITE_PHOTOS", "Zrób zdjęcia na wizji")
NOTE = ("HAS_SITE_NOTE", "Zapisz notatkę z wizji")
SCOPE = ("HAS_WRITTEN_SCOPE", "Spisz zakres")
OFFER = ("HAS_ACCEPTED_OFFER", "Poczekaj, aż klient zaakceptuje ofertę")
DEPOSIT = ("HAS_DEPOSIT", "Potwierdź zaliczkę")
DATE = ("HAS_AGREED_DATE", "Ustal termin z klientem")
PROTOCOL = ("HAS_SIGNED_PROTOCOL", "Dodaj podpisany protokół")

PROCESSES = {
    ("BIZNES", "Biznes: sprzedaż"): [
        ("zapytanie", []),
        ("kwalifikacja", []),
        ("oferta", [NIP, NEED]),
        ("negocjacje", []),
        ("wdrożenie", [OFFER, DATE]),
        ("opieka", []),
    ],
    ("INSTALACJE", "Instalacje: sprzedaż"): [
        ("zapytanie", []),
        ("wizja lokalna", []),
        ("oferta", [PHOTOS, NOTE]),
        ("negocjacje", []),
        ("montaż", []),
        ("odbiór", [PROTOCOL]),
        ("serwis", []),
    ],
    ("SOFTWARE", "Software: sprzedaż"): [
        ("zapytanie", []),
        ("rozmowa", []),
        ("wycena", [SCOPE]),
        ("projekt", [OFFER, DEPOSIT]),
        ("wdrożenie", []),
        ("utrzymanie", []),
    ],
    ("SKLEPY", "Sklepy: sprzedaż"): [
        ("zapytanie", []),
        ("oferta", []),
        ("zamówienie", [OFFER]),
        ("odbiór", []),
    ],
}
REASONS = {
    "WON": ["cena", "zaufanie do firmy", "szybka odpowiedź", "termin", "zakres i jakość"],
    "LOST": [
        "cena",
        "za późna odpowiedź",
        "termin",
        "wybrał inną firmę",
        "zrezygnował z zakupu",
        "brak kontaktu",
    ],
    "CANCELLED": ["pomyłka albo spam", "druga sprawa o tym samym", "nie robimy tego"],
}


def add(apps, _schema_editor):
    pipelines = apps.get_model("cases", "Pipeline").objects
    stages = apps.get_model("cases", "Stage").objects
    gates = apps.get_model("cases", "StageGate").objects
    reasons = apps.get_model("cases", "OutcomeReason").objects
    for (line, name), steps in PROCESSES.items():
        pipeline = pipelines.create(line=line, kind="SALE", name=name)
        for position, (stage_name, asked) in enumerate(steps, start=1):
            stage = stages.create(
                pipeline=pipeline,
                name=stage_name,
                position=position,
                is_final=position == len(steps),
            )
            for rule, message in asked:
                gates.create(stage=stage, rule=rule, message=message)
    for outcome, names in REASONS.items():
        for name in names:
            reasons.create(outcome=outcome, name=name)


class Migration(migrations.Migration):
    dependencies = [("cases", "0001_initial")]
    # why noop: cases may already stand on these stages, so going back leaves them where they are.
    # Going forward again then stops on the unique names; clear the tables of 0001 first.
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
