"""AMA-23 collector: download registered sources into data/raw/ and record checksums in the registry.

Respects robots.txt and waits between requests to the same host. Sites that refuse automated
download keep status `registered`; a team member saves the page from a browser as
data/raw/<slug>.html (or .pdf) and the next run checksums it.
"""
from __future__ import annotations

import datetime as dt
import time
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlparse

from .common import RAW, read_registry, raw_file, sha256_file, slug, write_registry

USER_AGENT = "Mozilla/5.0 (compatible; AMA-course-collector/0.1; university project)"
DELAY_S = 1.5
_robots: dict[str, urllib.robotparser.RobotFileParser] = {}
_last_hit: dict[str, float] = {}


def allowed(url: str) -> bool:
    host = urlparse(url).netloc
    if host not in _robots:
        # Fetch robots.txt with our own User-Agent: RobotFileParser.read() uses Python's default one,
        # which some sites answer with 403, and the parser then treats the whole site as disallowed.
        rp = urllib.robotparser.RobotFileParser()
        try:
            body, _ = download(f"https://{host}/robots.txt")
            rp.parse(body.decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as e:
            rp.parse([] if e.code >= 404 else ["User-agent: *", "Disallow: /"])  # 401/403 = keep out
        except (urllib.error.URLError, TimeoutError):
            rp.parse([])  # unreachable robots.txt: allowed, as crawlers usually assume
        _robots[host] = rp
    return _robots[host].can_fetch(USER_AGENT, url)


def download(url: str) -> tuple[bytes, str]:
    host = urlparse(url).netloc
    wait = DELAY_S - (time.time() - _last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read(), r.headers.get_content_type()
    finally:
        _last_hit[host] = time.time()


def run(only: list[str] | None = None, force: bool = False) -> int:
    columns, rows = read_registry()
    RAW.mkdir(exist_ok=True)
    today = dt.date.today().isoformat()
    failed = 0
    for row in rows:
        sid = row["source_id"]
        if only and sid not in only:
            continue
        existing = raw_file(sid)
        if row["status"] in ("excluded", "superseded") or (existing and not force and row["sha256"]):
            continue
        if existing and not force:  # saved manually: checksum only
            note = "manual"
        else:
            if not allowed(row["url"]):
                print(f"SKIP robots  {sid}")
                failed += 1
                continue
            try:
                body, ctype = download(row["url"])
            except (urllib.error.URLError, TimeoutError) as e:
                print(f"FAIL {getattr(e, 'code', e)}  {sid}  (save it manually as data/raw/{slug(sid)}.html)")
                failed += 1
                continue
            ext = ".pdf" if ctype == "application/pdf" else ".json" if ctype == "application/json" else ".html"
            existing = RAW / (slug(sid) + ext)
            existing.write_bytes(body)
            note = "downloaded"
        row.update(sha256=sha256_file(existing), status="collected",
                   retrieved_at=today if note == "downloaded" else row["retrieved_at"] or today)
        print(f"OK   {note:10} {sid}")
    write_registry(columns, rows)
    return failed
