"""The log cannot be cleaned, so events never carry prices, costs or what somebody wrote."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


OFFER_CREATED = _event("offer.created", "kind", "line", "number", "copied_from")
# `undone`: what has changed in an approved offer, so it needs another approval; `approved_by`
# says whose it was.
# `line_id`: only one line was written.
VERSION_CHANGED = _event("offer.version.changed", "version", "undone", "approved_by", "line_id")
VERSION_SENT = _event("offer.version.sent", "version", "kind", "approval", "reason")
VERSION_ADDED = _event("offer.version.added", "version")
# `opens_sending`: the deadline is over and nobody has been told yet that the offer may go out
# without the owner.
APPROVAL_ASKED = _event("offer.approval.asked", "version", "step", "opens_sending")
APPROVAL_WITHDRAWN = _event("offer.approval.withdrawn", "version")
OFFER_APPROVED = _event("offer.approved", "version", "as_deputy")
OFFER_RETURNED = _event("offer.returned", "version", "as_deputy")
APPROVAL_OPENED = _event("offer.approval.opened", "version")
DECISION_DUE = _event(
    "offer.decision.due", "version", "step", "count", "answer_due_at", "opens_sending"
)
SENDING_DUE = _event("offer.sending.due", "version")
OFFER_ENDING = _event("offer.ending", "version", "valid_until")
UNAPPROVED_SEEN = _event("offer.unapproved.seen", "version")
ANSWER_DUE_SET = _event("offer.answer_due.set", "answer_due_at")
DEPUTY_SET = _event("offer.deputy.set", "person_id", "first_day", "last_day")
DEPUTY_ENDED = _event("offer.deputy.ended", "person_id")
LEAD_CHANGED = _event("offer.lead.changed", "person_id", "previous_id")
MEMBER_JOINED = _event("offer.member.joined", "person_id")
COMMENT_ADDED = _event("offer.comment.added", "comment_id", "line_id")
OFFER_ACCEPTED = _event("offer.accepted", "version", "variant_id")
OFFER_REJECTED = _event("offer.rejected", "version")
OFFER_EXPIRED = _event("offer.expired", "version")
PDF_MADE = _event("offer.pdf.made", "version")
# Each time, so the log knows who could have passed the link on.
LINK_GIVEN = _event("offer.link.given", "version")
# `mail_id`: to whom and what it says stays with the offer.
MAIL_ASKED = _event("offer.mail.asked", "version", "mail_id")
MAIL_SENT = _event("offer.mail.sent", "version", "mail_id")
# `refused`: the address is wrong. Otherwise the mailbox did not work for hours.
MAIL_FAILED = _event("offer.mail.failed", "version", "mail_id", "refused")

EVENTS = (
    OFFER_CREATED,
    VERSION_CHANGED,
    VERSION_SENT,
    VERSION_ADDED,
    APPROVAL_ASKED,
    APPROVAL_WITHDRAWN,
    OFFER_APPROVED,
    OFFER_RETURNED,
    APPROVAL_OPENED,
    DECISION_DUE,
    SENDING_DUE,
    OFFER_ENDING,
    UNAPPROVED_SEEN,
    ANSWER_DUE_SET,
    DEPUTY_SET,
    DEPUTY_ENDED,
    LEAD_CHANGED,
    MEMBER_JOINED,
    COMMENT_ADDED,
    OFFER_ACCEPTED,
    OFFER_REJECTED,
    OFFER_EXPIRED,
    PDF_MADE,
    LINK_GIVEN,
    MAIL_ASKED,
    MAIL_SENT,
    MAIL_FAILED,
)
