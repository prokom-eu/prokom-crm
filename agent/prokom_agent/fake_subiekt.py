"""A stand-in for Subiekt: invented customers, kept in memory (the real reading: step 0.8)."""

from collections.abc import Sequence

from prokom_agent.batches import Content, Page, Record

PRACTICE_CUSTOMERS: tuple[Content, ...] = (
    {"name": "Hotel Halny (przykład)", "nip": "1111111111", "city": "Rabka-Zdrój"},
    {"name": "Pensjonat Jodła (przykład)", "nip": "2222222222", "city": "Zakopane"},
    {"name": "Karczma Watra (przykład)", "nip": None, "city": "Nowy Targ"},
)


class FakeSubiekt:
    kind = "customers"
    format_version = 1

    def __init__(self, customers: Sequence[Content] = PRACTICE_CUSTOMERS) -> None:
        self.customers = list(customers)

    def read(self, after: str | None, limit: int) -> Page:
        start = int(after or 0)
        chosen = self.customers[start : start + limit]
        records = tuple(Record(str(start + n), row) for n, row in enumerate(chosen, start=1))
        end = start + len(records)
        return Page(records, str(end), is_last=end == len(self.customers))
