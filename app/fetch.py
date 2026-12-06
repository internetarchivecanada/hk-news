#!/usr/bin/env python3
"""Read the text of each catalogued article from its Wayback Machine copy.

  fetch.py run [--workers 6] [--limit N] [--site apple|stand|citizen]
  fetch.py stats
  fetch.py requeue errors

Resumable: a row with body_state NULL is still to do. ok = text recovered;
none = copy read but no article text in it; missing = the copy could not be played back;
error = a temporary failure (will be retried by `requeue errors`).
"""
import sys
import time
import argparse
import threading
from concurrent.futures import ThreadPoolExecutor
import requests

from common import connect, ensure_schema, tsv_text
from extract import EXTRACT

UA = "WaybackMachineLabs-HKNews-rebuild/1.0 (Internet Archive; info@archive.org)"
ARC = "https://web.archive.org/web/{ts}id_/{url}"
S = requests.Session()
S.headers["User-Agent"] = UA
lock = threading.Lock()


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def get_page(ts, url):
    last = None
    for i in range(5):
        try:
            r = S.get(ARC.format(ts=ts, url=url), timeout=90)
            if r.status_code in (429, 502, 503, 504):
                time.sleep(15 * (i + 1))
                last = r.status_code
                continue
            return r
        except requests.RequestException as e:
            last = str(e)
            time.sleep(5 * (i + 1))
    raise RuntimeError("fetch failed: %s" % last)


def one(row):
    rid, site, ts, url = row
    try:
        r = get_page(ts, url)
    except Exception as e:  # noqa: BLE001
        return rid, "error", {}
    if r.status_code in (403, 404, 410):
        return rid, "missing", {}
    if r.status_code != 200:
        return rid, "error", {}
    h = r.content.decode("utf-8", "replace")
    d = EXTRACT[site](h)
    body = d.get("body") or ""
    state = "ok" if len(body) >= 40 else "none"
    if state == "none" and d.get("snippet_only"):
        d["snippet"] = d["snippet_only"]
    return rid, state, d


SQL = """UPDATE articles SET body_state=%s, title=COALESCE(%s,title), byline=COALESCE(%s,byline),
         pub_date=COALESCE(%s,pub_date), snippet=%s, body_text=%s, tsv=to_tsvector('simple', %s),
         fetched_at=now() WHERE id=%s"""


def save(c, rid, state, d):
    body = d.get("body") or None
    snippet = (body or d.get("snippet") or "")[:240] or None
    tv = tsv_text(d.get("title"), d.get("byline"), body)
    c.execute(SQL, (state, d.get("title"), d.get("byline"), d.get("pub_date"), snippet, body, tv, rid))


ORDER = ("CASE site WHEN 'stand' THEN 0 WHEN 'citizen' THEN 1 ELSE 2 END, "
         "coalesce(url_date, pub_date) DESC NULLS LAST, id")


def run(workers, limit, site):
    ensure_schema()
    done = 0
    with connect() as c, ThreadPoolExecutor(workers) as ex:
        while True:
            q = "SELECT id, site, ts, url FROM articles WHERE body_state IS NULL"
            args = []
            if site:
                q += " AND site=%s"
                args.append(site)
            q += " ORDER BY " + ORDER + " LIMIT 300"
            rows = c.execute(q, args).fetchall()
            if not rows:
                log("queue empty")
                return
            for rid, state, d in ex.map(one, rows):
                with lock:
                    save(c, rid, state if state != "error" else "error", d)
                done += 1
            log("done %d (last batch of %d)" % (done, len(rows)))
            if limit and done >= limit:
                return


def stats():
    with connect() as c:
        for r in c.execute("SELECT site, coalesce(body_state,'to do'), count(*) FROM articles GROUP BY 1,2 ORDER BY 1,2"):
            print(*r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "stats", "requeue"])
    ap.add_argument("what", nargs="?")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--site")
    a = ap.parse_args()
    if a.cmd == "stats":
        stats()
    elif a.cmd == "requeue":
        with connect() as c:
            c.execute("UPDATE articles SET body_state=NULL WHERE body_state IN ('error')")
    else:
        run(a.workers, a.limit, a.site)


if __name__ == "__main__":
    main()
