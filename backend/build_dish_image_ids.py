"""Build stable dish-ID to local-photo mappings from the source dataset."""

import json
import re
from pathlib import Path

from app.dish_images import image_url_for_dish


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "dishes.json"
OUTPUT_PATH = ROOT / "data" / "dish_image_ids.json"
VARIANT = re.compile(r"\s+\((?:Regular|Large|Special|Combo)\)$", re.IGNORECASE)


def main() -> None:
    dishes = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    mapping = {
        dish["id"]: image_url_for_dish(dish["name"])
        for dish in dishes
    }
    OUTPUT_PATH.write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    names = {
        VARIANT.sub("", dish["name"]).strip().casefold()
        for dish in dishes
        if mapping[dish["id"]]
    }
    print(json.dumps({
        "dataset_rows": len(dishes),
        "mapped_ids": sum(value is not None for value in mapping.values()),
        "mapped_base_dishes": len(names),
        "unmapped_base_dishes": sorted({
            VARIANT.sub("", dish["name"]).strip()
            for dish in dishes
            if mapping[dish["id"]] is None
        }),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
