"""Regression checks for exact dish-to-photo mapping."""

import json
import re
from pathlib import Path

from app.dish_images import image_url_for_dish


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "dishes.json"
IMAGE_ROOT = ROOT.parent / "frontend" / "public"


def test_known_photos_match_only_their_dishes():
    assert image_url_for_dish("Idli Sambar") == "/images/idli_sambar.png"
    assert image_url_for_dish("Idli Sambar (Regular)") == "/images/idli_sambar.png"
    assert image_url_for_dish("Masala Dosa") == "/images/masala_dosa.png"
    assert image_url_for_dish("Mysore Masala Dosa") == "/images/mysore_masala_dosa.png"
    assert image_url_for_dish("Paneer Butter Masala") == "/images/commons_paneer_butter_masala.jpg"
    assert image_url_for_dish("Rava Upma") == "/images/commons_rava_upma.jpg"
    assert image_url_for_dish("Plain Dosa") is None


def test_every_dataset_row_has_only_a_verified_local_photo_or_none():
    dishes = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    assert len(dishes) == 3000

    variant = re.compile(r"\s+\((?:Regular|Large|Special|Combo)\)$", re.I)
    seen = {}
    for dish in dishes:
        image = image_url_for_dish(dish["name"], dish["id"])
        assert image == image_url_for_dish(dish["name"])
        if image is None:
            continue
        assert image.startswith("/images/")
        assert (IMAGE_ROOT / image.lstrip("/")).is_file()
        base_name = variant.sub("", dish["name"]).casefold()
        if base_name in seen:
            assert seen[base_name] == image
        else:
            seen[base_name] = image

    id_map = json.loads((ROOT / "data" / "dish_image_ids.json").read_text(encoding="utf-8"))
    assert set(id_map) == {dish["id"] for dish in dishes}

    # Different named dishes never share one of the reviewed photo files.
    assert len(seen.values()) == len(set(seen.values()))


def test_unknown_and_unavailable_photos_never_guess_a_category_image():
    for name in (
        "Pongal", "Biryani", "Pulao", "Chapati", "Butter Chicken",
        "Lemon Rice", "Grilled Chicken Bowl",
    ):
        assert image_url_for_dish(name) is None
    assert image_url_for_dish(None) is None
    assert image_url_for_dish("") is None
