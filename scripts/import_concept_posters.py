"""Import a verified documentary concept-poster handoff bundle.

Only the mapped WebP previews are published. Original PNG files remain in the
user's A-machine archive, and unrelated catalogue records are preserved.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://aikingtai-ctrl.github.io/documentary-classroom-library/"
SPECIAL_ARTWORK = {
    "TH-DOC-WD-NEXT-Q20496021": {
        "kind": "film_frame",
        "displayLabel": "真实影片剧照 · 公有领域",
        "provider": "Wikimedia Commons 原片画面",
        "sourceUrl": "https://commons.wikimedia.org/wiki/File:Sct._Clemensbro_i_Aarhus_01.jpg",
    },
    "TH-DOC-EXT5415": {
        "kind": "film_frame",
        "displayLabel": "影片关联剧照 · CC0",
        "provider": "Wikimedia Commons CC0 影片关联照片",
        "sourceUrl": "https://commons.wikimedia.org/wiki/File:Ivens_Joris_1912_De_Wigwam.jpg",
    },
    "TH-DOC-EXT0641": {
        "kind": "film_frame",
        "displayLabel": "真实影片画面 · 来源可查",
        "provider": "Wikimedia Commons《Manhatta》数字拷贝 02:30 截帧",
        "sourceUrl": "https://commons.wikimedia.org/wiki/File:Manhatta_(1921).webm",
    },
    "TH-DOC-WD-NEXT-Q4220870": {
        "kind": "film_frame",
        "displayLabel": "真实影片画面 · 来源可查",
        "provider": "Wikimedia Commons《Kino-Eye》数字拷贝 10:00 截帧",
        "sourceUrl": "https://commons.wikimedia.org/wiki/File:%D0%9A%D0%B8%D0%BD%D0%BE%D0%B3%D0%BB%D0%B0%D0%B7_-_Kino-eye_(1924)_%D0%B4%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D0%BB%D1%8C%D0%BD%D1%8B%D0%B9_%D1%84%D0%B8%D0%BB%D1%8C%D0%BC.webm",
    },
    "TH-DOC-EXT4641": {
        "kind": "concept_poster",
        "displayLabel": "剧情片概念海报 · 待复核",
        "provider": "本项目概念海报（题材待复核）",
    },
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Original published handoff ZIP")
    parser.add_argument("--dry-run", action="store_true", help="Verify without writing")
    args = parser.parse_args()

    with ZipFile(args.bundle) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("manifest.json"))
        mapping = json.loads(archive.read("app/posters.json"))
        files = manifest["files"]
        listed = {item["path"] for item in files}
        if len(listed) != len(files) or names != listed | {"manifest.json", "README.md"}:
            raise ValueError("Bundle members do not match the manifest")
        if manifest["mappingCount"] != len(mapping) or len(mapping) != 260:
            raise ValueError("Unexpected poster mapping count")
        if manifest["payloadFileCount"] != len(files):
            raise ValueError("Unexpected payload file count")

        payload: dict[str, bytes] = {}
        for item in files:
            name = item["path"]
            if name.startswith("/") or ".." in Path(name).parts or "\\" in name:
                raise ValueError(f"Unsafe bundle member: {name}")
            data = archive.read(name)
            if len(data) != item["bytes"] or digest(data) != item["sha256"]:
                raise ValueError(f"Bundle hash mismatch: {name}")
            if name.startswith("public/posters/"):
                payload[name] = data

    library = json.loads(gzip.decompress((ROOT / "data/library_full.json.gz").read_bytes()))
    valid_ids = {str(film["id"]) for film in library["films"]}
    catalog_path = ROOT / "data/poster_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(catalog, dict) or len(payload) != len(mapping):
        raise ValueError("Catalogue or bundle image count is invalid")

    updated = dict(catalog)
    overlap = 0
    to_copy: list[tuple[Path, bytes]] = []
    for film_id, poster_url in mapping.items():
        if film_id not in valid_ids or not film_id.startswith("TH-DOC-"):
            raise ValueError(f"Unrecognized film ID: {film_id}")
        if not isinstance(poster_url, str) or not poster_url.startswith("/posters/"):
            raise ValueError(f"Invalid poster URL for {film_id}")
        filename = poster_url.removeprefix("/posters/")
        if Path(filename).name != filename or not filename.endswith(".webp"):
            raise ValueError(f"Invalid poster filename: {filename}")
        member = "public/posters/" + filename
        if member not in payload:
            raise ValueError(f"Missing WebP for {film_id}: {member}")
        data = payload[member]
        target = ROOT / "posters" / filename
        if target.exists():
            if digest(target.read_bytes()) != digest(data):
                raise ValueError(f"Existing poster differs: {target}")
        else:
            to_copy.append((target, data))
        previous = catalog.get(film_id)
        if isinstance(previous, dict) and previous.get("kind") in {"poster", "concept_poster", "film_frame"}:
            if previous.get("url") != SITE_URL + "posters/" + filename:
                raise ValueError(f"Existing original poster would be replaced: {film_id}")
        if film_id in catalog:
            overlap += 1
        special = SPECIAL_ARTWORK.get(film_id)
        updated[film_id] = {
            "kind": "concept_poster",
            "provider": "本项目原创概念海报",
            "provenance": {
                "assetSha256": digest(data),
                "bundle": args.bundle.name,
                "bundleCreatedAtUtc": manifest["createdAtUtc"],
                "note": (
                    "Source-labelled film image in the archive, not AI concept artwork."
                    if special and special["kind"] == "film_frame"
                    else "Archive flags this as a fiction-film concept poster pending catalogue review."
                    if film_id == "TH-DOC-EXT4641"
                    else "AI concept artwork, not an official film poster or film frame."
                ),
            },
            "url": SITE_URL + "posters/" + filename,
        }
        if special:
            updated[film_id].update(special)

    print(json.dumps({
        "mapped": len(mapping),
        "existing_catalog": len(catalog),
        "overlap": overlap,
        "new_unique_image_ids": len(mapping) - overlap,
        "final_catalog": len(updated),
        "webp_to_copy": len(to_copy),
        "dry_run": args.dry_run,
    }, ensure_ascii=False))
    if args.dry_run:
        return 0

    for target, data in to_copy:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + ".tmp")
        temp.write_bytes(data)
        os.replace(temp, target)
    temp_catalog = catalog_path.with_name(catalog_path.name + ".tmp")
    temp_catalog.write_text(
        json.dumps(updated, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temp_catalog, catalog_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
