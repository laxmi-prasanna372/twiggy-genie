
import pytest


def can_place_order(customer_approved, high_value_approved, total):
    if not customer_approved:
        return False

    if total > 2000 and not high_value_approved:
        return False

    return True


@pytest.mark.parametrize(
    "customer_approved, high_value_approved, total, expected",
    [
        (False, False, 500, False),
        (True, False, 500, True),
        (True, False, 2000, True),
        (True, False, 2001, False),
        (True, True, 2001, True),
        (False, True, 3000, False),
    ],
)
def test_order_approval_requirements(
    customer_approved,
    high_value_approved,
    total,
    expected
):
    assert can_place_order(
        customer_approved,
        high_value_approved,
        total
    ) is expected
