#!/usr/bin/env python3
"""Load the capture-index files (tools/cdx_pull.py) into the articles table.

One row per article. The copy we read is the newest 200 copy on or before the
site's cutoff day (common.CUTOFF); when there is none, the earliest copy.
Safe to re-run: new articles are added and counts refreshed; text is untouched.
"""
import sys
import glob
import os
import io
from common import connect, ensure_schema, classify, CUTOFF

DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/tmp/hk-news-build/cdx")


def main():
    ensure_schema()
    with connect() as c:
        c.execute("DROP TABLE IF EXISTS stage")
        c.execute("CREATE UNLOGGED TABLE stage (site text, key text, section text, url_date text, url text, ts text)")
        n = kept = 0
        with c.cursor() as cur, cur.copy("COPY stage FROM STDIN") as cp:
            for f in sorted(glob.glob(os.path.join(DIR, "*.tsv"))):
                with open(f, encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        p = line.split()
                        n += 1
                        if len(p) < 5:
                            continue
                        ts, url = p[1], p[2]
                        k = classify(url)
                        if not k:
                            continue
                        site, key, sec, d = k
                        cp.write_row((site, key, sec, d, url, ts))
                        kept += 1
        print("lines", n, "article captures", kept, flush=True)
        cutoff_sql = "CASE site " + " ".join("WHEN '%s' THEN '%s'" % (s, d) for s, d in CUTOFF.items()) + " END"
        c.execute("CREATE INDEX ON stage (site, key)")
        c.execute("""
        INSERT INTO articles (site, key, url, ts, first_ts, last_ts, ncap, section, url_date, pub_date)
        SELECT DISTINCT ON (site, key) site, key, url, ts,
               min(ts) OVER w, max(ts) OVER w, count(*) OVER w, section, nullif(url_date,'')::date, nullif(url_date,'')::date
        FROM stage
        WINDOW w AS (PARTITION BY site, key)
        ORDER BY site, key, (ts <= (%s)) DESC,
                 CASE WHEN ts <= (%s) THEN ts END DESC, ts ASC
        ON CONFLICT (site, key) DO UPDATE SET first_ts=excluded.first_ts, last_ts=excluded.last_ts, ncap=excluded.ncap
        """.replace("(%s)", "(" + cutoff_sql + ")"))
        c.execute("DROP TABLE stage")
        for r in c.execute("SELECT site, count(*) FROM articles GROUP BY 1"):
            print(r)


if __name__ == "__main__":
    main()
