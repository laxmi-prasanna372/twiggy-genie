
from types import SimpleNamespace

import pytest

from app.mcp_server import validate_customer_budget


def make_user(budget):
    return SimpleNamespace(budget=budget)


def test_cart_within_budget_is_allowed():
    validate_customer_budget(
        make_user(500),
        400
    )


def test_cart_equal_to_budget_is_allowed():
    validate_customer_budget(
        make_user(500),
        500
    )


def test_cart_above_budget_is_rejected():
    with pytest.raises(ValueError, match="exceeds"):
        validate_customer_budget(
            make_user(500),
            600
        )


def test_invalid_zero_budget_is_rejected():
    with pytest.raises(ValueError, match="valid customer budget"):
        validate_customer_budget(
            make_user(0),
            100
        )


def test_missing_budget_is_rejected():
    with pytest.raises(ValueError, match="valid customer budget"):
        validate_customer_budget(
            make_user(None),
            100
        )


def test_zero_cart_total_is_allowed_with_valid_budget():
    validate_customer_budget(
        make_user(500),
        0
    )
