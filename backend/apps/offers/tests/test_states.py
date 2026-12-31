from itertools import product

import pytest

from apps.offers.domain.states import OfferState, OfferStateError, require_move

DRAFT, SENT = OfferState.DRAFT, OfferState.SENT
WAITING, APPROVED = OfferState.WAITING, OfferState.APPROVED
ACCEPTED, REJECTED, EXPIRED = OfferState.ACCEPTED, OfferState.REJECTED, OfferState.EXPIRED
ALLOWED = {
    (DRAFT, WAITING),
    (DRAFT, SENT),
    (WAITING, DRAFT),
    (WAITING, APPROVED),
    (WAITING, SENT),
    (APPROVED, DRAFT),
    (APPROVED, SENT),
    (SENT, ACCEPTED),
    (SENT, REJECTED),
    (SENT, EXPIRED),
    (SENT, DRAFT),
    (REJECTED, DRAFT),
    (EXPIRED, DRAFT),
}


@pytest.mark.parametrize(("start", "end"), [*product(OfferState, OfferState)])
def test_offer_goes_only_where_the_document_lets_it(start: OfferState, end: OfferState) -> None:
    if (start, end) in ALLOWED:
        require_move(start, end)
    else:
        with pytest.raises(OfferStateError):
            require_move(start, end)
