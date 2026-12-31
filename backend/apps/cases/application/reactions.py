from apps.cases.application.events import ANSWER_MISSED
from apps.cases.application.work import number_if_news, people_who_see
from apps.cases.permissions import MODULE
from core.auth.application.people import owners
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify


@subscriber("cases.tell_owners_about_waiting", events={ANSWER_MISSED.name})
def tell_owners_about_waiting(event: RecordedEvent, clock: Clock) -> None:
    """Only the number: the message stays readable also after the right to the case is gone."""
    if event.case_id is None:
        return
    number = number_if_news(event.case_id, missed_at=event.occurred_at)
    if number is None:
        return
    notify(
        event,
        recipients=people_who_see(event.case_id, owners().values_list("pk", flat=True)),
        text=f"Minął termin odpowiedzi w sprawie {number}.",
        clock=clock,
        module=MODULE.code,
    )
