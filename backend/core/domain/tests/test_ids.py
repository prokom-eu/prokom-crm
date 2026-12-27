from dataclasses import FrozenInstanceError
from uuid import UUID

import pytest

from core.domain.ids import InvalidObjectKindError, ObjectRef, new_id

CUSTOMER_ID = UUID("01939f3a-7c00-7000-8000-000000000001")


def test_later_identifier_sorts_after_an_earlier_one() -> None:
    ids = [new_id() for _ in range(1000)]

    assert ids == sorted(ids)
    assert [str(value) for value in ids] == sorted(str(value) for value in ids)


def test_identifiers_do_not_repeat() -> None:
    assert len({new_id() for _ in range(1000)}) == 1000


def test_identifier_survives_being_written_as_text() -> None:
    value = new_id()

    assert UUID(str(value)) == value
    assert value.version == 7


def test_references_to_the_same_object_are_equal() -> None:
    assert ObjectRef("customer", CUSTOMER_ID) == ObjectRef("customer", CUSTOMER_ID)
    assert ObjectRef("customer", CUSTOMER_ID) != ObjectRef("case", CUSTOMER_ID)


def test_reference_cannot_be_redirected() -> None:
    ref = ObjectRef("customer", CUSTOMER_ID)

    with pytest.raises(FrozenInstanceError):
        ref.id = new_id()  # type: ignore[misc]  # why: the test breaks the rule on purpose


@pytest.mark.parametrize(
    "kind", ["", "Customer", "customer card", "customer\n", "1st", "klient-ą", "a" * 51]
)
def test_reference_rejects_a_kind_that_is_not_a_plain_name(kind: str) -> None:
    with pytest.raises(InvalidObjectKindError) as caught:
        ObjectRef(kind, CUSTOMER_ID)

    assert caught.value.details == {"kind": kind}


def test_reference_rejects_an_identifier_given_as_text() -> None:
    """Text never equals a UUID, so such a reference would silently match nothing."""
    with pytest.raises(TypeError):
        ObjectRef("customer", str(CUSTOMER_ID))  # type: ignore[arg-type]  # why: on purpose
