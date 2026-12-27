"""Exact, reviewed dish image mappings.

Unknown dishes deliberately return None. A neutral UI placeholder is safer
than displaying a photograph of a different dish.
"""

import json
import re
from functools import lru_cache
from pathlib import Path


_VARIANT = re.compile(r"\s+\((?:Regular|Large|Special|Combo)\)$", re.IGNORECASE)

# These files were inspected in the repository. Do not add category-based
# fallbacks here: a mapping must identify the pictured dish itself.
_DISH_IMAGES = {
    "idli sambar": "/images/idli_sambar.png",
    "masala dosa": "/images/masala_dosa.png",
    "mysore masala dosa": "/images/mysore_masala_dosa.png",
    "south indian breakfast combo": "/images/south_indian_breakfast_combo.png",
}

_MANIFEST_PATH = Path(__file__).resolve().parents[1] / "data" / "dish_image_manifest.json"
_ID_MAP_PATH = Path(__file__).resolve().parents[1] / "data" / "dish_image_ids.json"
_UNVERIFIED_DISHES = {"grilled chicken bowl", "lemon rice"}


@lru_cache(maxsize=4)
def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


@lru_cache(maxsize=1)
def _manifest_images() -> dict[str, str]:
    manifest = _read_json(_MANIFEST_PATH)
    return {
        name.strip().casefold(): entry["image_url"]
        for name, entry in manifest.items()
        if isinstance(name, str)
        and isinstance(entry, dict)
        and isinstance(entry.get("image_url"), str)
    }


def image_url_for_dish(name: str | None = None, dish_id: str | None = None) -> str | None:
    key = None
    if name:
        base_name = _VARIANT.sub("", name).strip()
        key = base_name.casefold()
        if key in _UNVERIFIED_DISHES:
            return None
    if dish_id:
        id_map = _read_json(_ID_MAP_PATH)
        mapped = id_map.get(str(dish_id))
        if isinstance(mapped, str) and mapped.startswith("/images/"):
            return mapped
    if not name:
        return None
    return _DISH_IMAGES.get(key) or _manifest_images().get(key)
