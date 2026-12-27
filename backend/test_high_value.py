
import pytest


HIGH_VALUE_THRESHOLD = 2000


@pytest.mark.parametrize(
    "amount, expected",
    [
        (100, False),
        (2000, False),
        (2001, True),
        (2500, True),
        (5000, True),
    ],
)
def test_high_value_approval_threshold(amount, expected):
    assert (amount > HIGH_VALUE_THRESHOLD) is expected
