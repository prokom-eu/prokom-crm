import pytest

from core.dataclass.classes import DataClass, highest


@pytest.mark.parametrize(
    ("classes", "expected"),
    [
        ([DataClass.PUBLIC], DataClass.PUBLIC),
        ([DataClass.PUBLIC, DataClass.INTERNAL], DataClass.INTERNAL),
        ([DataClass.CONFIDENTIAL, DataClass.INTERNAL], DataClass.CONFIDENTIAL),
        ([DataClass.NEVER_FOR_AI, DataClass.CONFIDENTIAL], DataClass.NEVER_FOR_AI),
    ],
)
def test_mixed_data_is_as_secret_as_its_most_secret_part(
    classes: list[DataClass], expected: DataClass
) -> None:
    assert highest(classes) is expected
