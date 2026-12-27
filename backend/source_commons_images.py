"""Fetch exact-match, permissively licensed food photos from Commons.

This uses category listings rather than the temporarily rate-limited search
API. It saves 960px thumbnails only when the title/description names the
requested dish and the file has CC0, public-domain, CC BY, or CC BY-SA terms.
Each saved asset receives a source/license record in the manifest.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BACKEND_ROOT = Path(__file__).resolve().parent
DATA_PATH = BACKEND_ROOT / "data" / "dishes.json"
MANIFEST_PATH = BACKEND_ROOT / "data" / "dish_image_manifest.json"
IMAGE_DIR = BACKEND_ROOT.parent / "frontend" / "public" / "images"
USER_AGENT = "TwiggyGenie/1.0 (open food image sourcing; local project)"
ALLOWED_LICENSES = {"cc0", "pdm", "public domain", "cc by", "cc by-sa"}
MAX_IMAGE_BYTES = 20 * 1024 * 1024

CATEGORY_ALIASES = {
    "Butter Chicken": ["Murgh Makhani"],
    "Chocolate Brownie": ["Brownie"],
    "Chole Bhature": ["Chole Bhature"],
    "Crab Masala": ["Crab Curry"],
    "Bhel Puri": ["Bhelpuri"],
    "Chettinad Chicken": ["Chicken Chettinad"],
    "Chicken Kathi Roll": ["Kati roll", "Kathi roll"],
    "Hyderabadi Chicken Biryani": ["Hyderabadi biryani"],
    "Dal Makhani": ["Dal Makhani"],
    "Egg Biryani": ["Egg Biryani"],
    "Egg Fried Rice": ["Egg Fried Rice"],
    "Fish Fry": ["Fish Fry"],
    "Fruit Custard": ["Fruit Custard"],
    "Grilled Chicken Bowl": ["Grilled Chicken"],
    "Gulab Jamun": ["Gulab Jamun"],
    "Jeera Rice": ["Jeera Rice"],
    "Kadai Paneer": ["Kadai Paneer"],
    "Kung Pao Chicken": ["Kung Pao Chicken"],
    "Lemon Rice": ["Lemon Rice"],
    "Medu Vada": ["Vada"],
    "Millet Khichdi": ["Khichdi"],
    "Mutton Biryani": ["Mutton Biryani"],
    "Paneer Biryani": ["Paneer Biryani"],
    "Pav Bhaji": ["Pav Bhaji"],
    "Peanut Chikki": ["Chikki"],
    "Prawn Curry": ["Prawn Curry"],
    "Quinoa Salad": ["Quinoa Salad"],
    "Rasmalai": ["Rasmalai"],
    "Rogan Josh": ["Rogan Josh"],
    "Schezwan Fried Rice": ["Schezwan Fried Rice"],
    "Sprouts Chaat": ["Sprouts Chaat"],
    "Vada Pav": ["Vada Pav"],
    "Medu Vada": ["Vada"],
    "Pani Puri": ["Panipuri", "Gol gappa"],
    "Paneer Butter Masala": ["Paneer-based dishes"],
    "Veg Dum Biryani": ["Vegetable biryani", "Veg biryani"],
    "Veg Hakka Noodles": ["Hakka noodles"],
    "Veg Manchurian": ["Vegetable Manchurian"],
    "Veg Thali (Coastal)": ["Thali"],
}


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).casefold()
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", value))


def slug(value: str) -> str:
    return "_".join(normalized(value).split())


def request_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read())
        except HTTPError as exc:
            if exc.code != 429 or attempt == 1:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = max(15, int(retry_after))
            except ValueError:
                delay = 8 * (attempt + 1)
            time.sleep(delay)
    raise RuntimeError("Commons request retry budget exhausted")


def category_candidates(name: str) -> list[dict]:
    aliases = CATEGORY_ALIASES.get(name, [])
    categories = list(dict.fromkeys([name, *aliases]))
    candidates: list[dict] = []
    seen: set[str] = set()
    for category in categories:
        params = urlencode({
            "action": "query",
            "generator": "categorymembers",
            "gcmtitle": f"Category:{category.replace(' ', '_')}",
            "gcmnamespace": 6,
            "gcmlimit": 50,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": 960,
            "format": "json",
        })
        payload = request_json(f"https://commons.wikimedia.org/w/api.php?{params}")
        pages = payload.get("query", {}).get("pages", {})
        for page in pages.values():
            info_rows = page.get("imageinfo", [])
            if not info_rows:
                continue
            info = info_rows[0]
            metadata = info.get("extmetadata", {})
            title = page.get("title", "").removeprefix("File:")
            description = html.unescape(re.sub(r"<[^>]*>", " ", metadata.get("ImageDescription", {}).get("value", "")))
            search_text = normalized(f"{title} {description}")
            wanted_terms = [name, *CATEGORY_ALIASES.get(name, [])]
            if not any(
                all(word in search_text for word in normalized(term).split())
                for term in wanted_terms
            ):
                continue
            license_name = html.unescape(metadata.get("LicenseShortName", {}).get("value", "")).strip()
            normalized_license = normalized(license_name)
            if not (
                normalized_license in ALLOWED_LICENSES
                or normalized_license.startswith("cc by ")
                or normalized_license.startswith("cc by sa ")
                or normalized_license.startswith("public domain")
            ):
                continue
            if "nc" in normalized_license or "nd" in normalized_license:
                continue
            thumbnail = info.get("thumburl")
            if not thumbnail or thumbnail in seen:
                continue
            seen.add(thumbnail)
            candidates.append({
                "title": title,
                "description": description,
                "thumbnail": thumbnail,
                "source_url": info.get("descriptionurl", ""),
                "creator": html.unescape(metadata.get("Artist", {}).get("value", "")).strip(),
                "license": license_name,
                "license_url": metadata.get("LicenseUrl", {}).get("value", ""),
            })
        # Commons asks clients to keep a low request rate. A request is made
        # only when the previous category call has completed.
        time.sleep(2.5)
    if not candidates:
        # Commons categories are incomplete. Search for the exact food name
        # before deciding that a dish needs the neutral placeholder.
        for term in [name, *aliases]:
            params = urlencode({
                "action": "query",
                "generator": "search",
                "gsrsearch": f'filetype:bitmap "{term}"',
                "gsrnamespace": 6,
                "gsrlimit": 30,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 960,
                "format": "json",
            })
            payload = request_json(f"https://commons.wikimedia.org/w/api.php?{params}")
            for page in payload.get("query", {}).get("pages", {}).values():
                info_rows = page.get("imageinfo", [])
                if not info_rows:
                    continue
                info = info_rows[0]
                metadata = info.get("extmetadata", {})
                title = page.get("title", "").removeprefix("File:")
                description = html.unescape(re.sub(r"<[^>]*>", " ", metadata.get("ImageDescription", {}).get("value", "")))
                search_text = normalized(f"{title} {description}")
                if not all(word in search_text for word in normalized(term).split()):
                    continue
                license_name = html.unescape(metadata.get("LicenseShortName", {}).get("value", "")).strip()
                normalized_license = normalized(license_name)
                if not (
                    normalized_license in ALLOWED_LICENSES
                    or normalized_license.startswith("cc by ")
                    or normalized_license.startswith("cc by sa ")
                    or normalized_license.startswith("public domain")
                ) or "nc" in normalized_license or "nd" in normalized_license:
                    continue
                thumbnail = info.get("thumburl")
                if not thumbnail or thumbnail in seen:
                    continue
                seen.add(thumbnail)
                candidates.append({
                    "title": title,
                    "description": description,
                    "thumbnail": thumbnail,
                    "source_url": info.get("descriptionurl", ""),
                    "creator": html.unescape(metadata.get("Artist", {}).get("value", "")).strip(),
                    "license": license_name,
                    "license_url": metadata.get("LicenseUrl", {}).get("value", ""),
                })
            if candidates:
                break
            time.sleep(2.5)
    return candidates


def fetch_image(url: str) -> tuple[bytes, str]:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "image/*"})
    with urlopen(request, timeout=45) as response:
        content_type = response.headers.get_content_type()
        if content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise ValueError(f"Unsupported image content type: {content_type}")
        data = response.read(MAX_IMAGE_BYTES + 1)
        if not data or len(data) > MAX_IMAGE_BYTES:
            raise ValueError("Image is empty or larger than 20 MiB")
        return data, content_type


def file_extension(content_type: str) -> str:
    return {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[content_type]


def main() -> None:
    dishes = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    variant = re.compile(r"\s+\((?:Regular|Large|Special|Combo)\)$", re.IGNORECASE)
    names = sorted({variant.sub("", row["name"]).strip() for row in dishes})
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
    used_hashes = {
        hashlib.sha256(path.read_bytes()).hexdigest()
        for path in IMAGE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    }
    added: list[dict] = []
    skipped: list[dict] = []

    for index, name in enumerate(names, start=1):
        if name.casefold() in {"idli sambar", "masala dosa", "mysore masala dosa"}:
            continue
        if any(existing.casefold() == name.casefold() for existing in manifest):
            continue
        try:
            candidates = category_candidates(name)
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            skipped.append({"name": name, "reason": f"Commons request failed: {exc}"})
            if isinstance(exc, HTTPError) and exc.code == 429:
                skipped.extend(
                    {"name": remaining, "reason": "Not queried because Commons rate limited this run"}
                    for remaining in names[index:]
                    if not any(existing.casefold() == remaining.casefold() for existing in manifest)
                )
                break
            continue

        saved = False
        for candidate in candidates:
            try:
                image_data, content_type = fetch_image(candidate["thumbnail"])
            except (HTTPError, URLError, TimeoutError, ValueError) as exc:
                skipped.append({"name": name, "reason": f"Thumbnail download failed: {exc}"})
                continue
            digest = hashlib.sha256(image_data).hexdigest()
            target = IMAGE_DIR / f"commons_{slug(name)}{file_extension(content_type)}"
            if digest in used_hashes and not target.exists():
                skipped.append({"name": name, "reason": "Duplicate image bytes already used"})
                continue
            if not target.exists():
                target.write_bytes(image_data)
            used_hashes.add(digest)
            manifest[name] = {
                "image_url": f"/images/{target.name}",
                "title": candidate["title"],
                "creator": candidate["creator"] or "Creator not listed on Commons",
                "license": candidate["license"],
                "license_url": candidate["license_url"],
                "source_url": candidate["source_url"],
            }
            added.append({"name": name, "file": target.name, "source": candidate["source_url"], "license": candidate["license"]})
            saved = True
            break
        if not saved and not candidates:
            skipped.append({"name": name, "reason": "No exact-match permissively licensed photo found"})
        if index % 10 == 0:
            print(f"Checked {index}/{len(names)} dish names")

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    attribution = ["# Food photo attribution", "", "All Commons photos are stored locally and served from this site.", "Please retain these attributions and license links when redistributing.", ""]
    for name, entry in sorted(manifest.items()):
        attribution += [
            f"## {name}",
            f"- Local file: `{entry['image_url']}`",
            f"- Original title: {entry.get('title', name)}",
            f"- Creator: {entry.get('creator', 'Not listed')}",
            f"- License: {entry.get('license', 'Not listed')}",
            f"- License details: {entry.get('license_url', '')}",
            f"- Source: {entry.get('source_url', '')}",
            "",
        ]
    (IMAGE_DIR / "ATTRIBUTION.md").write_text("\n".join(attribution), encoding="utf-8")
    print(json.dumps({"dataset_names": len(names), "added": added, "skipped": skipped}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
