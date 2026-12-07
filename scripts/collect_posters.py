#!/usr/bin/env python3
"""Collect source-linked documentary images without title-based guessing.

The output contains only verified film-ID matches.  A separate append-only
progress log makes long runs resumable, including after an interrupted run.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import threading
import time
from datetime import datetime, timezone
from urllib import error, parse, request


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_INPUT = DATA_DIR / "library_full.json.gz"
DEFAULT_OUTPUT = DATA_DIR / "poster_catalog.json"
UPSTREAM = "https://documentary-classroom-library.fondcream1.chatgpt.site"
USER_AGENT = "JintaiDocumentaryPosterCollector/1.0 (catalogue source verification)"
IDFA_ID = re.compile(r"^TH-DOC-IDFA-([0-9a-fA-F-]{36})$")
WD_ID = re.compile(r"^TH-DOC-WD-NEXT-(Q[1-9][0-9]*)$")
IMDB_ID = re.compile(r"tt[0-9]{7,10}")
IDFA_GENERIC_IMAGE_IDS = {
    "52eee587-9bd4-4c1f-93c0-bff06e2ba4fd",  # IDFA brand placeholder
    "8c57494e-8f83-47c5-bef2-59dba217f37e",  # The One Minutes sponsor card
    "720af39d-bde7-4250-a3d2-402dd1db04d8",  # The One Minutes sponsor card
    "627c2075-bf0d-4545-8c28-e6a50bd864c3",  # The One Minutes sponsor card
    "2cf89053-009c-47ba-b74a-c75df2d882bf",  # The One Minutes sponsor card
    "63c2ee10-056a-4590-b47d-305fa3cca092",  # The One Minutes sponsor card
    "eb4f040b-5b9c-46fa-87fd-1536578c3d72",  # The One Minutes sponsor card
    "72161328-aa34-432f-b83a-fbe935436736",  # The One Minutes sponsor card
    "67d660b2-a98f-483c-bdf7-ea0cb2f9ca82",  # The One Minutes sponsor card
    "1bc8595e-e546-48a7-8b61-1061c8e6a204",  # The One Minutes sponsor card
    "8c635dfd-3d1c-47cc-b50f-3ed0b78b559e",  # The One Minutes sponsor card
    "a94d3f6b-9e1e-41b3-9415-bb89cb59ed44",  # 26.000 gezichten junior shared classroom frame
    "1617c20f-7ef1-4974-97bc-4281f3eb2747",  # 26.000 gezichten junior shared classroom frame
    "5cf1ca61-b7e2-4797-8849-871de5d52d6f",  # 26.000 gezichten junior shared classroom frame
    "d4b718d6-ae5d-4d5e-99d1-7b11471d6507",  # 26.000 gezichten junior shared classroom frame
    "56abf1f7-ae98-47d3-b19b-bfda2bce753d",  # 26.000 gezichten junior shared classroom frame
    "63addd09-df11-419e-b977-6033b9e9225d",  # 26.000 gezichten junior shared classroom frame
    "b6cffe0f-6e68-4ab9-8b5c-c81d56db7efe",  # 26.000 gezichten junior shared classroom frame
    "eb79a697-252e-4b79-a80b-d0d1a0297d30",  # unrelated-film duplicate frame
    "dc099548-9fe8-4490-a260-4865fd2745f0",  # unrelated-film duplicate frame
}


class RateLimited(RuntimeError):
    """Stop the entire collection run when a source responds with HTTP 429."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def chunks(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


class RequestGate:
    """A shared minimum interval, even when two network workers are active."""

    def __init__(self, interval: float):
        self.interval = max(0.0, interval)
        self.lock = threading.Lock()
        self.next_at = 0.0
        self.rate_limited = False

    def wait(self):
        with self.lock:
            if self.rate_limited:
                raise RateLimited("HTTP 429 received; no further requests will be sent")
            delay = self.next_at - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_at = time.monotonic() + self.interval

    def stop_for_rate_limit(self):
        with self.lock:
            self.rate_limited = True


def fetch(url: str, gate: RequestGate, *, method: str = "GET", max_bytes: int = 2_000_000) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json,text/html,image/*;q=0.8"}
    last_error: Exception | None = None
    for attempt in range(4):
        gate.wait()
        req = request.Request(url, headers=headers, method=method)
        try:
            with request.urlopen(req, timeout=18) as response:
                if method == "HEAD":
                    return b""
                body = response.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise ValueError(f"response exceeds {max_bytes} bytes: {url}")
                return body
        except error.HTTPError as exc:
            last_error = exc
            if exc.code == 429:
                gate.stop_for_rate_limit()
                raise RateLimited(f"HTTP 429 from {parse.urlparse(url).hostname}") from exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 3:
                break
            retry_after = exc.headers.get("Retry-After", "")
            delay = float(retry_after) if retry_after.isdigit() else 2**attempt
            time.sleep(min(15.0, delay))
        except (error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt == 3:
                break
            time.sleep(min(8.0, 2**attempt))
    assert last_error is not None
    raise last_error


def fetch_json(url: str, gate: RequestGate) -> dict:
    value = json.loads(fetch(url, gate).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


class MetaImages(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        if tag.lower() != "meta":
            return
        attr = dict(attrs)
        key = (attr.get("property") or attr.get("name") or "").lower()
        if key in ("og:image", "twitter:image"):
            value = html.unescape(attr.get("content") or "").strip()
            if value and value != "[object Object]":
                parsed = parse.urlparse(value)
                if parsed.scheme == "https" and parsed.hostname:
                    self.images.append(value)


def idfa_url_from_record(film: dict) -> str | None:
    urls = [film.get("sourceUrl")]
    urls.extend(m.get("url") for m in film.get("materials", []) if isinstance(m, dict))
    for value in urls:
        if not isinstance(value, str):
            continue
        parsed = parse.urlparse(value)
        if parsed.scheme != "https" or parsed.hostname not in ("idfa.nl", "www.idfa.nl"):
            continue
        match = re.search(r"/film/([0-9a-fA-F-]{36})(?:/|$)", parsed.path)
        if match:
            return f"https://www.idfa.nl/en/film/{match.group(1)}/"
    return None


def idfa_favorite_image(page: str, expected_uuid: str) -> tuple[str, str] | None:
    """Read the exact film's official card image when og:image is malformed."""
    match = re.search(r'<script\b[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S | re.I)
    if not match:
        return None
    try:
        data = json.loads(match.group(1))
    except (json.JSONDecodeError, TypeError):
        return None
    queries = (((data.get("props") or {}).get("pageProps") or {}).get("dehydratedState") or {}).get("queries") or []
    for query in queries:
        film = (((query.get("state") or {}).get("data") or {}).get("film"))
        if not isinstance(film, dict):
            continue
        if str(film.get("id", "")).lower() != expected_uuid.lower():
            raise ValueError("official IDFA page film ID differs from the requested UUID")
        favorite = ((film.get("publications") or {}).get("favoriteImage") or {})
        if not isinstance(favorite, dict):
            return None
        for image_format in ("webp", "jpeg"):
            variants = favorite.get(image_format) or []
            valid = []
            for item in variants:
                if not isinstance(item, dict):
                    continue
                url = item.get("url")
                width = item.get("width")
                parsed = parse.urlparse(url or "")
                if (isinstance(width, int) and width >= 300
                        and parsed.scheme == "https" and parsed.hostname == "my.idfa.nl"
                        and parsed.path.startswith("/image-transforms/")
                        and parsed.path.lower().endswith((".webp", ".jpeg", ".jpg"))):
                    valid.append((width, url))
            if valid:
                card = min(valid, key=lambda item: abs(item[0] - 400))[1]
                original = max(valid, key=lambda item: item[0])[1]
                return card, original
        return None
    return None


def idfa_generic_image(url: str) -> bool:
    path = parse.urlparse(url).path.lower()
    return any(f"/image-transforms/{image_id}/" in path for image_id in IDFA_GENERIC_IMAGE_IDS)


def idfa_image(film: dict, gate: RequestGate) -> tuple[dict | None, str]:
    film_id = str(film.get("id", ""))
    direct = IDFA_ID.fullmatch(film_id)
    source_url = (
        f"https://www.idfa.nl/en/film/{direct.group(1)}/" if direct else idfa_url_from_record(film)
    )
    if not source_url and film_id.startswith("TH-DOC-EXT"):
        detail_url = UPSTREAM + "/api/library?id=" + parse.quote(film_id, safe="")
        detail = fetch_json(detail_url, gate).get("film")
        if isinstance(detail, dict) and detail.get("id") == film_id:
            source_url = idfa_url_from_record(detail)
    if not source_url:
        return None, "no IDFA source URL"

    page = fetch(source_url, gate).decode("utf-8", errors="replace")
    source_uuid = re.search(r"/film/([0-9a-fA-F-]{36})(?:/|$)", parse.urlparse(source_url).path)
    if not source_uuid:
        return None, "official IDFA source URL has no film UUID"
    structured = idfa_favorite_image(page, source_uuid.group(1))
    if structured:
        card_image, original_image = structured
        try:
            fetch(card_image, gate, method="HEAD")
        except (error.HTTPError, error.URLError, TimeoutError, OSError):
            structured = None
    if structured:
        field = "__NEXT_DATA__.film.publications.favoriteImage"
    else:
        parser = MetaImages()
        parser.feed(page)
        if not parser.images:
            return None, "official IDFA page has no usable image metadata"
        original_image = parser.images[0]
        parsed_image = parse.urlparse(original_image)
        if parsed_image.hostname == "idfa-core.prod.oberon.dev":
            card_image = parse.urlunparse(parsed_image._replace(netloc="my.idfa.nl"))
        elif parsed_image.hostname == "my.idfa.nl":
            card_image = original_image
        else:
            return None, "official IDFA image metadata points outside its known media hosts"
        if re.search(r"/2500\.jpe?g(?:\?|$)", card_image, re.I):
            small_image = re.sub(r"/2500(\.jpe?g)(?=\?|$)", r"/400\1", card_image, flags=re.I)
            try:
                fetch(small_image, gate, method="HEAD")
                card_image = small_image
            except (error.HTTPError, error.URLError, TimeoutError, OSError):
                pass
        field = "og:image or twitter:image"
    if idfa_generic_image(card_image) or idfa_generic_image(original_image):
        return None, "official IDFA metadata supplies a generic IDFA brand graphic"
    entry = {
        "url": card_image,
        "sourceUrl": source_url,
        "kind": "idfa_archive_image",
        "provenance": {
            "provider": "IDFA",
            "field": field,
            "originalImageUrl": original_image,
            "checkedAt": now(),
            "note": "Official archive image; not independently verified as an original poster.",
        },
    }
    return entry, ""


def claim_value(claims: dict, property_id: str) -> str | None:
    for claim in claims.get(property_id, []):
        if claim.get("rank") == "deprecated":
            continue
        value = ((claim.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if isinstance(value, str) and value:
            return value
    return None


def wikidata_batches(films: list[dict], gate: RequestGate) -> dict[str, tuple[dict | None, str]]:
    lookups: dict[str, tuple[dict | None, str]] = {}
    id_map = {WD_ID.fullmatch(str(f.get("id", ""))).group(1): str(f["id"]) for f in films}
    for batch in chunks(list(id_map), 50):
        api = (
            "https://www.wikidata.org/w/api.php?action=wbgetentities&ids="
            + "%7C".join(batch)
            + "&props=claims&format=json"
        )
        try:
            entities = fetch_json(api, gate).get("entities") or {}
            for qid in batch:
                entity = entities.get(qid) or {}
                lookups[id_map[qid]] = ((entity.get("claims") or {}), "")
        except RateLimited:
            raise
        except Exception as exc:
            for qid in batch:
                lookups[id_map[qid]] = (None, f"Wikidata {type(exc).__name__}: {exc}")
    return lookups


def imdb_image(imdb_id: str, gate: RequestGate, *, qid: str | None = None) -> tuple[dict | None, str]:
    if not IMDB_ID.fullmatch(imdb_id):
        return None, "invalid IMDb ID"
    api = f"https://v2.sg.media-imdb.com/suggestion/t/{imdb_id}.json"
    data = fetch_json(api, gate)
    exact = next((item for item in data.get("d", []) if item.get("id") == imdb_id), None)
    if not isinstance(exact, dict):
        return None, "IMDb suggestion has no exact ID match"
    image = (exact.get("i") or {}).get("imageUrl")
    parsed = parse.urlparse(image or "")
    if parsed.scheme != "https" or parsed.hostname != "m.media-amazon.com":
        return None, "IMDb exact match has no hosted image"
    card_image = image
    if re.search(r"\._V1_\.jpg$", parsed.path, re.I):
        small_image = re.sub(r"\._V1_\.jpg$", "._V1_UX400_.jpg", image, flags=re.I)
        try:
            fetch(small_image, gate, method="HEAD")
            card_image = small_image
        except (error.HTTPError, error.URLError, TimeoutError, OSError):
            pass
    return {
        "url": card_image,
        "sourceUrl": f"https://www.imdb.com/title/{imdb_id}/",
        "kind": "imdb_title_image",
        "provenance": {
            "provider": "IMDb suggestion",
            "field": "d[].i.imageUrl",
            "originalImageUrl": image,
            "exactImdbId": imdb_id,
            "wikidataId": qid,
            "checkedAt": now(),
            "note": "Exact title ID image; may be a still rather than a theatrical poster.",
        },
    }, ""


def wikidata_image(film: dict, claims: dict, gate: RequestGate) -> tuple[dict | None, str]:
    qid = WD_ID.fullmatch(str(film["id"])).group(1)
    filename = claim_value(claims, "P18")
    if filename:
        return {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/"
            + parse.quote(filename.replace(" ", "_"), safe="()")
            + "?width=400",
            "sourceUrl": f"https://www.wikidata.org/wiki/{qid}",
            "kind": "wikidata_commons_image",
            "provenance": {
                "provider": "Wikidata / Wikimedia Commons",
                "field": "P18",
                "wikidataId": qid,
                "fileName": filename,
                "checkedAt": now(),
                "note": "Wikidata item image; may be a still rather than a theatrical poster.",
            },
        }, ""
    imdb_id = claim_value(claims, "P345")
    if imdb_id:
        return imdb_image(imdb_id, gate, qid=qid)
    return None, "Wikidata has neither P18 nor P345"


def process_film(film: dict, wd: dict[str, tuple[dict | None, str]], gate: RequestGate) -> dict:
    film_id = str(film.get("id", ""))
    event = {"id": film_id, "checkedAt": now()}
    try:
        if WD_ID.fullmatch(film_id):
            claims, issue = wd.get(film_id, (None, "Wikidata lookup was not attempted"))
            if claims is None:
                raise RuntimeError(issue)
            entry, reason = wikidata_image(film, claims, gate)
        elif IDFA_ID.fullmatch(film_id) or film_id.startswith("TH-DOC-EXT"):
            entry, reason = idfa_image(film, gate)
        else:
            imdb_match = re.match(r"^TH-DOC-IMDB-(?:NEXT-)?(tt[0-9]{7,10})$", film_id)
            if imdb_match:
                entry, reason = imdb_image(imdb_match.group(1), gate)
            elif idfa_url_from_record(film):
                entry, reason = idfa_image(film, gate)
            else:
                entry, reason = None, "no verified image source identifier"
        if entry:
            event.update(status="found", entry=entry)
        else:
            event.update(status="missing", reason=reason)
    except RateLimited:
        raise
    except Exception as exc:
        event.update(status="error", reason=f"{type(exc).__name__}: {exc}")
    return event


def load_progress(path: Path) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                    if event.get("id") and event.get("status") in ("found", "missing", "error"):
                        latest[event["id"]] = event
                except json.JSONDecodeError:
                    continue  # An interrupted final line does not discard earlier checkpoints.
    return latest


def write_catalog(path: Path, catalog: dict[str, dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temp, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--group", choices=("wikidata", "idfa", "non-wikidata"),
        help="Collect Wikidata QID records, direct IDFA records, or other source-ID records",
    )
    parser.add_argument("--limit", type=int, help="Process the first N catalogue films, for a sample run")
    parser.add_argument("--max-new", type=int, help="Stop cleanly after at most N new checks this run")
    parser.add_argument("--id", action="append", dest="ids", help="Only process this exact film ID; repeatable")
    parser.add_argument("--workers", type=int, default=2, choices=(1, 2))
    parser.add_argument("--min-interval", type=float, default=0.45, help="Minimum seconds between any HTTP requests")
    parser.add_argument("--retry-missing", action="store_true")
    parser.add_argument("--refresh", action="store_true", help="Recheck found and missing records")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.max_new is not None and args.max_new < 1:
        parser.error("--max-new must be positive")
    if args.min_interval < 0:
        parser.error("--min-interval must not be negative")

    with gzip.open(args.input, "rt", encoding="utf-8") as handle:
        films = json.load(handle)["films"]
    if args.group == "wikidata":
        films = [film for film in films if WD_ID.fullmatch(str(film.get("id", "")))]
    elif args.group == "idfa":
        films = [film for film in films if IDFA_ID.fullmatch(str(film.get("id", "")))]
    elif args.group == "non-wikidata":
        films = [film for film in films if not WD_ID.fullmatch(str(film.get("id", "")))]
    if args.ids:
        wanted = set(args.ids)
        films = [film for film in films if film.get("id") in wanted]
        missing_ids = wanted - {film.get("id") for film in films}
        if missing_ids:
            parser.error("IDs not in input: " + ", ".join(sorted(missing_ids)))
    if args.limit is not None:
        films = films[: args.limit]

    progress_path = args.output.with_name("poster_progress.jsonl")
    progress = load_progress(progress_path)
    catalog: dict[str, dict] = {}
    if args.output.exists():
        existing = json.loads(args.output.read_text(encoding="utf-8"))
        if isinstance(existing, dict):
            catalog.update(existing)
    protected = {
        film_id for film_id, entry in catalog.items()
        if isinstance(entry, dict) and entry.get("kind") in {"poster", "concept_poster", "film_frame"}
    }
    for film_id, event in progress.items():
        if film_id in protected:
            continue
        if event["status"] == "found":
            catalog.setdefault(film_id, event["entry"])

    pending = [
        film for film in films
        if film.get("id") not in protected
        and (
            args.refresh
            or (
                film.get("id") not in catalog
                and (
                    film.get("id") not in progress
                    or progress[film["id"]]["status"] == "error"
                    or (args.retry_missing and progress[film["id"]]["status"] == "missing")
                )
            )
        )
    ]
    if args.max_new is not None:
        pending = pending[: args.max_new]
    gate = RequestGate(args.min_interval)

    counts = {"found": 0, "missing": 0, "error": 0}
    try:
        with progress_path.open("a", encoding="utf-8") as handle:
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
                for batch in chunks(pending, 50):
                    wd_batch = [film for film in batch if WD_ID.fullmatch(str(film.get("id", "")))]
                    wd = wikidata_batches(wd_batch, gate) if wd_batch else {}
                    futures = [pool.submit(process_film, film, wd, gate) for film in batch]
                    for future in concurrent.futures.as_completed(futures):
                        event = future.result()
                        handle.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
                        handle.flush()
                        progress[event["id"]] = event
                        counts[event["status"]] += 1
                        if event["status"] == "found":
                            catalog[event["id"]] = event["entry"]
                        elif args.refresh:
                            catalog.pop(event["id"], None)
                    os.fsync(handle.fileno())
                    write_catalog(args.output, catalog)
                    print(f"checked={sum(counts.values())}/{len(pending)} found={counts['found']} missing={counts['missing']} error={counts['error']}", flush=True)
    except RateLimited as exc:
        print(f"RATE_LIMITED: {exc}", flush=True)
        return 3
    finally:
        write_catalog(args.output, catalog)
    print(f"catalog_entries={len(catalog)} output={args.output}")
    return 0 if counts["error"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
