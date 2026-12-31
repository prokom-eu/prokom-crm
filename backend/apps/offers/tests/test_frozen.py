"""A sent version stays as it is, also when the code makes a mistake (KA 1 of step 1.14)."""

from collections.abc import Callable

import pytest
from django.db import ProgrammingError, transaction

from apps.offers.application.content import counted
from apps.offers.application.errors import OfferFrozenError
from apps.offers.application.queries import version_card
from apps.offers.application.writing import save_content
from apps.offers.domain.content import LineKind
from apps.offers.models import Offer, OfferLine, OfferVariant, OfferVersion
from apps.offers.tests.builders import sent, written
from tests.company import boss
from tests.goods import TODAY

pytestmark = pytest.mark.django_db


def parts(known: Offer) -> tuple[OfferVersion, OfferVariant, OfferLine]:
    line = OfferLine.objects.select_related("variant__version").get(variant__version__offer=known)
    return line.variant.version, line.variant, line


def _new_variant(version: OfferVersion) -> OfferVariant:
    return counted(version, 2, name="Dopisany", lines=(), day=TODAY).variant


def _moved_in(known: Offer) -> object:
    """A line of another offer, which is still a draft."""
    _, _, foreign = parts(written())
    return OfferLine.objects.filter(pk=foreign.pk).update(variant=parts(known)[1], position=2)


MISTAKES: dict[str, Callable[[Offer], object]] = {
    "change version": lambda one: one.versions.update(terms="Inne"),
    "unfreeze version": lambda one: one.versions.update(sent_at=None),
    "save version": lambda one: parts(one)[0].save(),
    "delete version": lambda one: one.versions.all()._raw_delete("default"),
    "change variant": lambda one: OfferVariant.objects.filter(version__offer=one).update(net=1),
    "delete variant": lambda one: parts(one)[1].delete(),
    "add variant": lambda one: _new_variant(parts(one)[0]).save(),
    "change line": lambda one: OfferLine.objects.filter(pk=parts(one)[2].pk).update(value=1),
    "delete line": lambda one: parts(one)[2].delete(),
    "add line": lambda one: OfferLine.objects.create(
        variant=parts(one)[1], position=2, kind=LineKind.TEXT, name="Dopisane"
    ),
    "move line in": _moved_in,
    "move line out": lambda one: OfferLine.objects.filter(pk=parts(one)[2].pk).update(
        variant=parts(written())[1], position=2
    ),
}


@pytest.mark.parametrize("mistake", MISTAKES)
def test_database_refuses_every_change_of_a_sent_version(mistake: str) -> None:
    known = sent()
    before = version_card(boss(), known.pk, 1, day=TODAY)

    with pytest.raises(ProgrammingError, match="sent version"), transaction.atomic():
        MISTAKES[mistake](known)

    assert version_card(boss(), known.pk, 1, day=TODAY) == before


def test_application_does_not_even_ask_the_database() -> None:
    version = parts(sent())[0]

    with pytest.raises(OfferFrozenError):
        save_content(version, [])


def test_draft_may_be_changed_and_taken_away() -> None:
    version, _, line = parts(written())

    OfferLine.objects.filter(pk=line.pk).update(name="Inna")
    version.variants.all().delete()
    version.delete()

    assert not OfferLine.objects.exists()
