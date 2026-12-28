"""KA1 of step 0.5: a field without a class of data stops CI and is named in the message."""

from django.db import models
from django.test.utils import isolate_apps

from core.auth.models import StaffUser
from core.dataclass.fields import internal
from tests.architecture.data_classes import fields_without_a_class, our_models


def test_every_field_has_a_class_of_data() -> None:
    assert fields_without_a_class(our_models()) == []


def test_models_of_the_system_are_looked_at() -> None:
    assert StaffUser in our_models()


@isolate_apps("core.events")
def test_table_made_by_django_gets_an_advice_that_can_be_followed() -> None:
    class Tag(models.Model):
        things = models.ManyToManyField("self")

        class Meta:
            app_label = "core_events"

    messages = fields_without_a_class([Tag.things.through])

    assert messages
    assert all("through" in message for message in messages)


@isolate_apps("core.events")
def test_forgotten_field_is_named() -> None:
    class Note(models.Model):
        id = internal(models.UUIDField(primary_key=True))
        phone = models.CharField(max_length=20)

        class Meta:
            app_label = "core_events"

    [message] = fields_without_a_class([Note])

    assert "Note.phone" in message
    assert "core/dataclass/fields.py" in message
