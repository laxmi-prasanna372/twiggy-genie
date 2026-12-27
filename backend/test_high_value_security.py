
import pytest


def requires_high_value_approval(total_amount, approval_recorded):
    return total_amount > 2000 and not approval_recorded


@pytest.mark.parametrize(
    "total, approved, expected",
    [
        (1500, False, False),
        (2000, False, False),
        (2001, False, True),
        (2500, False, True),
        (2500, True, False),
        (5000, True, False),
    ],
)
def test_high_value_approval_rule(total, approved, expected):
    assert requires_high_value_approval(
        total,
        approved
    ) is expected
