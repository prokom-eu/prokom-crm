import pytest

from apps.offers.domain.content import Layout, OfferVariantsError, require_variants_fit


@pytest.mark.parametrize(
    ("layout", "count"), [(Layout.SET, 1), (Layout.COMPARISON, 1), (Layout.COMPARISON, 3)]
)
def test_layout_holds_that_many_variants(layout: Layout, count: int) -> None:
    require_variants_fit(layout, count)


@pytest.mark.parametrize(
    ("layout", "count"),
    [(Layout.SET, 0), (Layout.SET, 2), (Layout.COMPARISON, 0), (Layout.COMPARISON, 4)],
)
def test_layout_with_too_few_or_too_many_variants_is_refused(layout: Layout, count: int) -> None:
    with pytest.raises(OfferVariantsError):
        require_variants_fit(layout, count)
