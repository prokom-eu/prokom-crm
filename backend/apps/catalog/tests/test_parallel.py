"""Two people press the button at the same moment (step 1.12)."""

import pytest

from apps.catalog.application.commands import add_bundle, import_products
from apps.catalog.application.dto import ImportedProduct, ImportResult, ItemData
from apps.catalog.application.errors import BundleNameTakenError
from apps.catalog.models import Bundle, Product
from apps.catalog.tests.builders import as_, boss, product
from tests.parallel import at_the_same_moment

pytestmark = pytest.mark.django_db(transaction=True)


def test_file_sent_twice_at_once_adds_the_products_once() -> None:
    user = boss()
    file = [ImportedProduct(key=str(number), name="Router") for number in range(200)]

    results = at_the_same_moment(*[lambda: import_products(as_(user), products=file)] * 2)

    added = [result.added for result in results if isinstance(result, ImportResult)]
    assert sorted(added) == [0, 200]
    assert Product.objects.count() == 200


def test_one_name_of_a_bundle_goes_to_one_person() -> None:
    user, items = boss(), [ItemData(product_id=product().pk)]

    results = at_the_same_moment(
        lambda: add_bundle(as_(user), name="Zestaw", items=items),
        lambda: add_bundle(as_(user), name="ZESTAW", items=items),
    )

    assert [type(result) for result in results].count(BundleNameTakenError) == 1
    assert Bundle.objects.count() == 1
