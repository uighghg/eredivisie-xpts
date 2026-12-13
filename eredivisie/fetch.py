"""Cached downloads with a provenance record.

Every download is saved under data/raw/ and described in data/raw/manifest.json
(source URL, fetch time, size, checksum), so a rerun does not have to fetch
everything again and it is always clear where a file came from and when.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import config

MANIFEST = "manifest.json"
_last_request = 0.0


class FetchError(RuntimeError):
    pass


def _load_manifest(raw_dir: Path) -> dict:
    path = raw_dir / MANIFEST
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _save_manifest(raw_dir: Path, manifest: dict) -> None:
    path = raw_dir / MANIFEST
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _download(url: str) -> tuple[bytes, str | None]:
    global _last_request
    wait = 1.5 - (time.monotonic() - _last_request)  # be polite: one request per 1.5 s
    if wait > 0:
        time.sleep(wait)
    request = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                if response.status != 200:
                    raise FetchError(f"HTTP {response.status} for {url}")
                body = response.read()
                _last_request = time.monotonic()
                return body, response.headers.get("Last-Modified")
        except Exception as error:  # network errors, timeouts, HTTP errors
            last_error = error
            time.sleep(3 * (attempt + 1))
    raise FetchError(f"Download failed after 3 attempts: {url} ({last_error})")


def fetch(url: str, name: str, *, max_age_hours: float | None, refresh: bool = False,
          offline: bool = False, raw_dir: Path | None = None) -> tuple[bytes, dict]:
    """Return (content, provenance) for `url`, cached as data/raw/<name>.

    max_age_hours=None means the file never goes stale (a finished season).
    refresh=True always downloads; offline=True never does.
    """
    raw_dir = raw_dir or config.RAW_DIR
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest(raw_dir)
    path = raw_dir / name
    entry = manifest.get(name)

    if path.exists() and entry and entry.get("url") == url:
        fetched = datetime.fromisoformat(entry["fetched_at"])
        age_hours = (datetime.now(timezone.utc) - fetched).total_seconds() / 3600
        fresh = max_age_hours is None or age_hours <= max_age_hours
        if offline or (fresh and not refresh):
            return path.read_bytes(), entry
    if offline:
        raise FetchError(f"Offline run, but {name} is not in the cache")

    body, last_modified = _download(url)
    if not body:
        raise FetchError(f"Empty response from {url}")
    path.write_bytes(body)
    entry = {
        "url": url,
        "fetched_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "http_last_modified": last_modified,
    }
    manifest[name] = entry
    _save_manifest(raw_dir, manifest)
    return body, entry
