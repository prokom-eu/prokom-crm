"""What the screen sends when a draft becomes something. The other apps check their own rules."""

from collections.abc import Mapping
from typing import Any

from rest_framework import serializers

from apps.capture.application.dto import AsCase, AsCustomer, AsTask
from apps.cases.application.dto import CaseData, NextStep
from apps.cases.application.kinds import CaseKind
from apps.cases.application.writing import LONGEST_DESCRIPTION, LONGEST_STEP, LONGEST_TITLE
from apps.customers.application.dto import CardData, PersonData
from apps.customers.application.kinds import CustomerKind
from apps.tasks.application.dto import CASE, CUSTOMER, TaskData
from apps.tasks.application.writing import LONGEST_LINE
from core.api.fields import MomentField, UniqueList, one_of, optional_text
from core.api.serializers import StrictSerializer
from core.domain.ids import ObjectRef
from core.domain.lines import BusinessLine

# With dashes and spaces; the domain says what is a number.
_LONGEST_NUMBER = 40


class DraftAsCustomerSerializer(StrictSerializer):
    """Only what is known after a short call; the rest is added on the card."""

    kind = one_of(CustomerKind)
    name = serializers.CharField(max_length=300)
    lines = UniqueList(child=one_of(BusinessLine), allow_empty=False)
    nip = optional_text(_LONGEST_NUMBER)
    first_name = optional_text(100)
    last_name = optional_text(100)
    phone = optional_text(_LONGEST_NUMBER)
    email = optional_text(254)
    # Left out: whoever finishes the draft.
    owner_id = serializers.UUIDField(required=False)


class DraftNextStepSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST_STEP)
    at = MomentField()


class DraftAsCaseSerializer(StrictSerializer):
    line = one_of(BusinessLine)
    kind = one_of(CaseKind)
    title = serializers.CharField(max_length=LONGEST_TITLE)
    description = optional_text(LONGEST_DESCRIPTION)
    # A known customer or a new one, or neither.
    customer_id = serializers.UUIDField(required=False)
    new_customer = DraftAsCustomerSerializer(required=False)
    # Both or neither: without them the case waits for somebody to take it.
    owner_id = serializers.UUIDField(required=False)
    next_step = DraftNextStepSerializer(required=False)


class DraftAsTaskSerializer(StrictSerializer):
    title = serializers.CharField(max_length=LONGEST_LINE)
    assignee_id = serializers.UUIDField()
    due_at = MomentField()
    # What it is about: one of them, or neither.
    case_id = serializers.UUIDField(required=False)
    customer_id = serializers.UUIDField(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if {"case_id", "customer_id"} <= attrs.keys():
            raise serializers.ValidationError(["Wskaż sprawę albo klienta, nie oba."])
        return attrs


class FinishedDraftSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    # Exactly one of the three.
    customer = DraftAsCustomerSerializer(required=False)
    case = DraftAsCaseSerializer(required=False)
    task = DraftAsTaskSerializer(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if len(attrs.keys() & {"customer", "case", "task"}) != 1:
            raise serializers.ValidationError(["Wybierz: klient, sprawa albo zadanie."])
        return attrs


def into_of(given: Mapping[str, Any]) -> AsCustomer | AsCase | AsTask:
    """The serializer has checked that there is exactly one."""
    if customer := given.get("customer"):
        return _customer(customer)
    if case := given.get("case"):
        return _case(case)
    return _task(given["task"])


def _customer(given: Mapping[str, Any]) -> AsCustomer:
    about_person = ("first_name", "last_name", "phone", "email")
    person = {name: given[name] for name in about_person if given.get(name)}
    return AsCustomer(
        card=CardData(
            kind=given["kind"], name=given["name"], lines=given["lines"], nip=given.get("nip", "")
        ),
        person=PersonData(**person, is_main=True) if person else None,
        owner_id=given.get("owner_id"),
    )


def _case(given: Mapping[str, Any]) -> AsCase:
    new_customer, next_step = given.get("new_customer"), given.get("next_step")
    return AsCase(
        line=given["line"],
        kind=given["kind"],
        case=CaseData(
            title=given["title"],
            description=given.get("description", ""),
            customer_id=given.get("customer_id"),
        ),
        new_customer=_customer(new_customer) if new_customer else None,
        owner_id=given.get("owner_id"),
        next_step=NextStep(**next_step) if next_step else None,
    )


def _task(given: Mapping[str, Any]) -> AsTask:
    task = TaskData(title=given["title"], assignee_id=given["assignee_id"], due_at=given["due_at"])
    for kind in (CASE, CUSTOMER):
        if about := given.get(f"{kind}_id"):
            return AsTask(task, ObjectRef(kind, about))
    return AsTask(task)
