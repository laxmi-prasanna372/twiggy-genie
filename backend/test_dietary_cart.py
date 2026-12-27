
from types import SimpleNamespace

import pytest

from app.mcp_server import validate_diet


def make_user(diet, allergens=None):
    return SimpleNamespace(
        diet=diet,
        allergens=allergens or []
    )


def make_dish(veg_type="veg", jain_friendly=False, allergens=None):
    return SimpleNamespace(
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        allergens=allergens or []
    )


def test_vegetarian_user_accepts_vegetarian_dish():
    validate_diet(
        make_user("veg"),
        make_dish(veg_type="veg")
    )


def test_vegetarian_user_rejects_nonvegetarian_dish():
    with pytest.raises(ValueError):
        validate_diet(
            make_user("veg"),
            make_dish(veg_type="nonveg")
        )


def test_jain_user_accepts_jain_friendly_dish():
    validate_diet(
        make_user("jain"),
        make_dish(veg_type="veg", jain_friendly=True)
    )


def test_jain_user_rejects_non_jain_friendly_dish():
    with pytest.raises(ValueError):
        validate_diet(
            make_user("jain"),
            make_dish(veg_type="veg", jain_friendly=False)
        )


def test_eggetarian_user_rejects_nonvegetarian_dish():
    with pytest.raises(ValueError):
        validate_diet(
            make_user("eggetarian"),
            make_dish(veg_type="nonveg")
        )


def test_allergen_match_is_rejected():
    with pytest.raises(ValueError, match="peanuts"):
        validate_diet(
            make_user("veg", allergens=["Peanuts"]),
            make_dish(veg_type="veg", allergens=["peanuts"])
        )


def test_dish_without_matching_allergens_is_accepted():
    validate_diet(
        make_user("veg", allergens=["peanuts"]),
        make_dish(veg_type="veg", allergens=["milk"])
    )


def test_invalid_diet_is_rejected():
    with pytest.raises(ValueError, match="Invalid customer diet"):
        validate_diet(
            make_user("unknown"),
            make_dish()
        )
