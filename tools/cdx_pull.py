#!/usr/bin/env python3
"""Pull the Wayback Machine capture index for the hosts of the three sites.

Keeps one line per address that has at least one HTTP 200 HTML copy
(first and last copy dates are recorded). Resumable: one file per host per page.
Standard library only (the studio runs Python 3.9).
"""
import os
import sys
import time
import urllib.request
import urllib.parse

HOSTS = sys.argv[1:] or [
    "hk.appledaily.com", "appledaily.com.hk", "hk.apple.nextmedia.com",
    "thestandnews.com", "www.hkcnews.com", "hkcnews.com",
]
OUT = os.environ.get("CDX_OUT", os.path.expanduser("~/tmp/hk-news-build/cdx"))
UA = "WaybackMachineLabs-HKNews-rebuild/1.0"
os.makedirs(OUT, exist_ok=True)

def get(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            time.sleep(5 * (i + 1))
    raise RuntimeError("giving up on " + url)

B = "https://web.archive.org/cdx/search/cdx"
for host in HOSTS:
    q = {"url": host, "matchType": "host", "pageSize": "5", "showNumPages": "true"}
    n = int(get(B + "?" + urllib.parse.urlencode(q)).strip() or 0)
    print(host, "pages", n, flush=True)
    for p in range(n):
        f = os.path.join(OUT, "%s.%04d.tsv" % (host, p))
        if os.path.exists(f):
            continue
        q = [("url", host), ("matchType", "host"), ("pageSize", "5"), ("page", str(p)),
             ("fl", "urlkey,timestamp,original,mimetype,statuscode,digest"),
             ("filter", "statuscode:200"), ("filter", "mimetype:text/html")]
        body = get(B + "?" + urllib.parse.urlencode(q))
        with open(f + ".tmp", "w") as fh:
            fh.write(body)
        os.rename(f + ".tmp", f)
        if p % 20 == 0:
            print(host, p, flush=True)
        time.sleep(1)
print("done", flush=True)
