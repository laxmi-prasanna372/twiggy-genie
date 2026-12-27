"""Audit every source dataset dish ID against local verified photo files."""

import hashlib
import json
import re
from pathlib import Path

from app.dish_images import image_url_for_dish


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "dishes.json"
IMAGE_ROOT = ROOT.parent / "frontend" / "public"
VARIANT = re.compile(r"\s+\((?:Regular|Large|Special|Combo)\)$", re.IGNORECASE)


def audit() -> dict:
    dishes = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    base_images: dict[str, str] = {}
    file_hashes: dict[str, str] = {}
    missing_files: list[str] = []
    mismatched_variants: list[str] = []
    duplicate_images: list[tuple[str, str, str]] = []
    missing: set[str] = set()

    for dish in dishes:
        name = dish["name"]
        base = VARIANT.sub("", name).strip().casefold()
        image = image_url_for_dish(name, dish["id"])
        if not image:
            missing.add(VARIANT.sub("", name).strip())
            continue
        local = IMAGE_ROOT / image.lstrip("/")
        if not local.is_file():
            missing_files.append(f"{dish['id']}:{image}")
            continue
        previous = base_images.setdefault(base, image)
        if previous != image:
            mismatched_variants.append(f"{dish['id']}:{name}:{previous}->{image}")
        digest = hashlib.sha256(local.read_bytes()).hexdigest()
        if digest in file_hashes and file_hashes[digest] != base:
            duplicate_images.append((file_hashes[digest], base, image))
        file_hashes[digest] = base

    return {
        "dataset_rows": len(dishes),
        "base_dishes": len({VARIANT.sub("", row["name"]).strip().casefold() for row in dishes}),
        "mapped_base_dishes": len(base_images),
        "mapped_ids": sum(image_url_for_dish(row["name"], row["id"]) is not None for row in dishes),
        "missing_base_dishes": sorted(missing),
        "missing_files": missing_files,
        "mismatched_variants": mismatched_variants,
        "duplicate_images": duplicate_images,
    }


if __name__ == "__main__":
    result = audit()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["missing_files"] or result["mismatched_variants"] or result["duplicate_images"]:
        raise SystemExit(1)
