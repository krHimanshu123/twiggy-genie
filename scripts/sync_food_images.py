"""Audit and optionally synchronize catalogue food photography.

The default mode is deterministic and offline: it audits the immutable contest
catalogue, validates the local manifest, and writes a coverage report. Network
sync is opt-in (`--sync --source wikimedia`) and never changes the dataset.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlparse
from io import BytesIO
from PIL import Image,ImageOps
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "twiggy_genie_v1"
IMAGE_DIR = ROOT / "frontend" / "public" / "images" / "food"
MANIFEST_PATH = IMAGE_DIR / "manifest.json"
REPORT_PATH = ROOT / "docs" / "reports" / "catalogue_image_coverage.json"
CACHE_PATH = ROOT / "docs" / "reports" / "food_image_sync_cache.json"

ALIASES = {}


def normalize(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", " ", (value or "").lower())
    value = re.sub(r"\b(regular|small|medium|large|combo|special)\b", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def image_valid(path: Path) -> tuple[bool, str]:
    if not path.is_file() or path.stat().st_size < 128:
        return False, "missing_or_too_small"
    try:
        with Image.open(path) as photo:
            photo.load()
            return min(photo.size)>=240, f"{photo.format} {photo.width}x{photo.height}"
    except (OSError,ValueError):
        return False,"decode_failed"


def load_rows() -> tuple[list[dict], list[dict]]:
    with (DATASET / "dishes.csv").open(newline="", encoding="utf-8") as handle:
        dishes = list(csv.DictReader(handle))
    with (DATASET / "restaurants.csv").open(newline="", encoding="utf-8") as handle:
        restaurants = list(csv.DictReader(handle))
    return dishes, restaurants


def load_manifest() -> list[dict]:
    if not MANIFEST_PATH.exists():
        return []
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def fetch_wikimedia(query: str, timeout: int = 20) -> dict | None:
    params = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrsearch={quote(query + ' food')}&gsrnamespace=6&gsrlimit=8"
        "&prop=imageinfo&iiprop=url%7Cextmetadata&iiurlwidth=1200&format=json"
    )
    request = Request(params, headers={"User-Agent": "TwiggyGenieImageSync/1.0 (catalogue audit)"})
    with urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode("utf-8"))
    pages = body.get("query", {}).get("pages", {})
    for page in sorted(pages.values(),key=lambda p:len(p["title"])):
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata",{})
        license = meta.get("LicenseShortName",{}).get("value")
        url = info.get("thumburl","")
        name = normalize(Path(page["title"].removeprefix("File:")).stem)
        if name!=query or license not in {"CC0","CC0 1.0"}: continue
        if urlparse(url).hostname!="upload.wikimedia.org" or not url.startswith("https://"): continue
        return {"url":url,"page":info["descriptionurl"],"license":license,
                "author":re.sub("<[^>]*>","",meta.get("Artist",{}).get("value",""))}
    return None


def download(url: str, destination: Path, retries: int = 3) -> bool:
    for attempt in range(retries):
        try:
            request = Request(url, headers={"User-Agent": "TwiggyGenieImageSync/1.0"})
            with urlopen(request, timeout=30) as response:
                payload = response.read(12_000_000)
            with Image.open(BytesIO(payload)) as photo:
                if min(photo.size)<300 or photo.width*photo.height>25000000: return False
                photo=ImageOps.exif_transpose(photo).convert("RGB")
                photo.thumbnail((900,900))
                photo.save(destination,"WEBP",quality=86)
            valid, _ = image_valid(destination)
            if valid:
                return True
        except Exception:
            if destination.exists():
                destination.unlink()
            if attempt < retries - 1:
                time.sleep(2**attempt)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="download missing images from the selected source")
    parser.add_argument("--source", choices=("wikimedia",), default="wikimedia")
    parser.add_argument("--limit", type=int, default=0, help="maximum missing families to attempt")
    parser.add_argument("--rate-limit-seconds", type=float, default=1.0)
    args = parser.parse_args()

    dishes, restaurants = load_rows()
    manifest = load_manifest()
    by_key = {normalize(item.get("normalized_dish_name", "")): item for item in manifest if image_valid(IMAGE_DIR / Path(item["local_image_path"]).name)[0]}
    aliases = {normalize(k): normalize(v) for k, v in ALIASES.items()}
    for item in manifest:
        for alias in item.get("aliases", []):
            aliases[normalize(alias)] = normalize(item.get("normalized_dish_name", ""))

    groups: dict[str, list[str]] = {}
    for dish in dishes:
        groups.setdefault(normalize(dish["name"]), []).append(dish["name"])
    covered: dict[str, dict] = {}
    for key in groups:
        source_key = key if key in by_key else aliases.get(key, key)
        if source_key in by_key:
            covered[key] = by_key[source_key]

    attempted: list[dict] = []
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}
    if args.sync:
        missing = [key for key in groups if key not in covered]
        if args.limit:
            missing = missing[: args.limit]
        for index,key in enumerate(missing):
            print(f"{index+1}/{len(missing)} {key}",flush=True)
            time.sleep(max(1,args.rate_limit_seconds))
            try:
                found=cache.get(key,{}).get("candidate")
                for attempt in range(3):
                    if found: break
                    try:
                        found=fetch_wikimedia(key)
                        break
                    except OSError:
                        if attempt==2: raise
                        time.sleep(2**attempt)
                cache[key]={"candidate":found}
                CACHE_PATH.write_text(json.dumps(cache,indent=2))
                if not found:
                    attempted.append({"normalized_dish_name": key, "status": "not_found"})
                    continue
                url, source_page = found["url"],found["page"]
                filename = re.sub(r"[^a-z0-9]+", "-", key).strip("-") + "-commons.webp"
                destination = IMAGE_DIR / filename
                if not download(url, destination):
                    attempted.append({"normalized_dish_name": key, "status": "download_invalid", "source": source_page})
                    continue
                digest = hashlib.sha256(destination.read_bytes()).hexdigest()
                if any(hashlib.sha256((IMAGE_DIR/Path(v["local_image_path"]).name).read_bytes()).hexdigest()==digest for v in by_key.values()):
                    attempted.append({"normalized_dish_name":key,"status":"duplicate"})
                    continue
                item = {
                    "normalized_dish_name": key,
                    "aliases": [],
                    "local_image_path": f"/images/food/{filename}",
                    "original_source": "Wikimedia Commons",
                    "license_or_provenance": found["license"],"source_url":source_page,"author":found["author"],"validated":True,
                    "representative": False,
                    "image_kind": "dish-specific",
                }
                manifest=[v for v in manifest if v["normalized_dish_name"]!=key]+[item]
                MANIFEST_PATH.write_text(json.dumps(manifest,indent=2))
                by_key[key] = item
                covered[key] = item
                attempted.append({"normalized_dish_name": key, "status": "downloaded", "source": source_page})
                time.sleep(max(0.0, args.rate_limit_seconds))
            except Exception as exc:
                attempted.append({"normalized_dish_name": key, "status": "provider_error", "error": type(exc).__name__})
        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    validation = []
    for item in manifest:
        local = str(item.get("local_image_path", "")).lstrip("/")
        path = ROOT / "frontend" / "public" / local
        valid, reason = image_valid(path)
        validation.append({"normalized_dish_name": item.get("normalized_dish_name"), "path": item.get("local_image_path"), "valid": valid, "reason": reason})

    normalized_names = sorted(groups)
    unresolved = [name for name in normalized_names if name not in covered]
    exact=sum(key in by_key for key in groups)
    hashes=[hashlib.sha256((IMAGE_DIR/Path(v["local_image_path"]).name).read_bytes()).hexdigest() for v in by_key.values()]
    report = {
        "inventory": {k:{"records":len(v),"names":sorted(set(v))} for k,v in sorted(groups.items())},
        "original_names":len(set(row["name"] for row in dishes)),
        "exact_images":exact,"duplicate_files":len(hashes)-len(set(hashes)),
        "alias_mappings":len(covered)-exact,"text_only":len(unresolved),
        "exact_percent":round(exact*100/len(groups),2),
        "records_resolved":sum(len(groups[k]) for k in covered),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset": {"dishes": len(dishes), "restaurants": len(restaurants), "normalized_dish_families": len(groups), "variant_families": sum(len(values) > 1 for values in groups.values()), "cities": sorted({row["city"] for row in restaurants}), "cuisine_distribution": dict(Counter(row["cuisine"] for row in restaurants))},
        "image_coverage": {"mapped_normalized_families": len(covered), "total_normalized_families": len(groups), "coverage_percent": round(len(covered) / len(groups) * 100, 2) if groups else 0, "dish_specific_families": sum(1 for item in covered.values() if item.get("image_kind", "dish-specific") == "dish-specific" and not item.get("representative", False)), "representative_families": sum(1 for item in covered.values() if item.get("representative", False)), "unresolved_families": unresolved},
        "validation": validation,
        "sync_attempts": attempted,
        "notes": ["The official CSV files were read-only inputs.", "Coverage is reported separately for dish-specific and representative images.", "Unresolved families render compact text."],
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(REPORT_PATH), "dishes": len(dishes), "normalized_families": len(groups), "mapped": len(covered), "unresolved": len(unresolved), "valid_assets": sum(x["valid"] for x in validation)}, indent=2))
    return int(any(not x["valid"] for x in validation) or len(set(hashes))!=len(hashes))


if __name__ == "__main__":
    raise SystemExit(main())
