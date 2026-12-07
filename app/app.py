#!/usr/bin/env python3
"""Hong Kong's closed independent news sites, rebuilt from Wayback Machine copies.

Apple Daily, Stand News and Citizen News. One searchable list of every article
address the Wayback Machine holds a copy of, with the text read from each copy.
Every view has its own address (GET parameters) and real links, so it can be archived.
"""
import os
import re
import time
import threading
import datetime
from urllib.parse import urlencode
from markupsafe import Markup, escape
from flask import Flask, jsonify, render_template, request, Response

from common import connect, SITES, search_tokens

app = Flask(__name__)
PER_PAGE = 25
SECTION_ZH = {
    "local": "本地", "news": "新聞", "realtime": "即時", "china": "中國", "international": "國際",
    "finance": "財經", "entertainment": "娛樂", "sports": "體育", "breaking": "突發", "columnist": "專欄",
    "lifestyle": "生活", "racing": "馬經", "opinion": "觀點", "supplement": "副刊", "property": "地產",
    "politics": "政治", "society": "社會", "culture": "文化", "etw": "英文", "investman": "投資",
}
_cache = {}
_lock = threading.Lock()


def cached(key, ttl, fn):
    now = time.monotonic()
    hit = _cache.get(key)
    if hit and now - hit[0] < ttl:
        return hit[1]
    with _lock:
        hit = _cache.get(key)
        if hit and time.monotonic() - hit[0] < ttl:
            return hit[1]
        val = fn()
        _cache[key] = (time.monotonic(), val)
        if len(_cache) > 400:
            for k in list(_cache)[:100]:
                _cache.pop(k, None)
        return val


def wayback(ts, url):
    return "https://web.archive.org/web/%s/%s" % (ts, url)


def human_ts(ts):
    try:
        return datetime.datetime.strptime(ts[:8], "%Y%m%d").strftime("%B %-d, %Y")
    except Exception:
        return ts


def fmt_n(n):
    return "{:,}".format(n or 0)


app.jinja_env.filters["n"] = fmt_n
app.jinja_env.globals.update(SITES=SITES, wayback=wayback, human_ts=human_ts, SECTION_ZH=SECTION_ZH)


def last_updated():
    def q():
        with connect() as c:
            r = c.execute("SELECT max(fetched_at) FROM articles").fetchone()[0]
        t = r or datetime.datetime.now(datetime.timezone.utc)
        hk = t.astimezone(datetime.timezone(datetime.timedelta(hours=-8)))
        return hk.isoformat(timespec="minutes"), hk.strftime("%B %-d, %Y, %-I:%M %p") + " PST"
    return cached("lu", 300, q)


@app.context_processor
def inject():
    iso, txt = last_updated()
    return {"updated_iso": iso, "updated_txt": txt}


def facets():
    def q():
        with connect() as c:
            sites = {r[0]: {"total": r[1], "read": r[2], "first": r[3], "last": r[4]} for r in c.execute(
                "SELECT site, count(*), count(*) FILTER (WHERE body_state='ok'), min(pub_date), max(pub_date) FROM articles GROUP BY 1")}
            years = {}
            for s, y, n in c.execute("SELECT site, extract(year FROM pub_date)::int, count(*) FROM articles "
                                     "WHERE pub_date IS NOT NULL GROUP BY 1,2 ORDER BY 2"):
                years.setdefault(s, []).append((y, n))
            sections = {}
            for s, sec, n in c.execute("SELECT site, section, count(*) FROM articles WHERE section IS NOT NULL "
                                       "GROUP BY 1,2 HAVING count(*) > 50 ORDER BY 3 DESC"):
                sections.setdefault(s, []).append((sec, n))
        return {"sites": sites, "years": years, "sections": sections}
    return cached("facets", 600, q)


def build_where(a):
    w, args = [], []
    if a["site"] in SITES:
        w.append("site = %s")
        args.append(a["site"])
    if a["year"]:
        w.append("pub_date >= %s AND pub_date < %s")
        args += [datetime.date(a["year"], 1, 1), datetime.date(a["year"] + 1, 1, 1)]
    if a["section"]:
        w.append("section = %s")
        args.append(a["section"])
    if a["writer"]:
        w.append("byline = %s")
        args.append(a["writer"])
    toks = search_tokens(a["q"])
    if toks:
        w.append("tsv @@ to_tsquery('simple', %s)")
        args.append(" & ".join("'" + t.replace("'", "''") + "'" for t in toks[:30]))
    if not a["unread"] and not a["q"]:
        w.append("title IS NOT NULL")
    return (" WHERE " + " AND ".join(w)) if w else "", args


def args_from_request():
    g = request.args
    try:
        year = int(g.get("year", "")) if g.get("year", "").isdigit() else None
        page = max(1, int(g.get("page", "1")))
    except ValueError:
        year, page = None, 1
    if year is not None and not 1990 <= year <= 2100:
        year = None
    return {"site": g.get("site", ""), "q": g.get("q", "").strip()[:200], "year": year,
            "section": g.get("section", "")[:40], "writer": g.get("writer", "")[:60],
            "unread": g.get("unread") == "1", "page": min(page, 400)}


def passage(body, q, width=70):
    """A short excerpt around the first search word, with every word marked.
    The raw text is cut on the search words and each piece is escaped on its own,
    so a word can never match inside an entity or a tag we added."""
    if not body:
        return None
    toks = sorted({t for t in re.findall(r"[\u3400-\u9fff]+|[A-Za-z0-9]+", q or "")}, key=len, reverse=True)
    if not toks:
        return escape(body[:160] + ("…" if len(body) > 160 else ""))
    rx = re.compile("|".join(re.escape(t) for t in toks), re.I)
    m = rx.search(body)
    if not m:
        return escape(body[:160] + ("…" if len(body) > 160 else ""))
    a, b = max(0, m.start() - width), min(len(body), m.end() + width)
    seg = body[a:b]
    out, last = [], 0
    for h in rx.finditer(seg):
        out.append(str(escape(seg[last:h.start()])))
        out.append("<mark>" + str(escape(h.group(0))) + "</mark>")
        last = h.end()
    out.append(str(escape(seg[last:])))
    return Markup(("… " if a else "") + "".join(out) + (" …" if b < len(body) else ""))


def run_query(a):
    where, args = build_where(a)
    key = ("count", where, tuple(map(str, args)))

    def cnt():
        with connect() as c:
            return c.execute("SELECT count(*) FROM articles" + where, args).fetchone()[0]
    total = cached(key, 120, cnt)
    off = (a["page"] - 1) * PER_PAGE
    with connect() as c:
        rows = c.execute("SELECT id, site, url, ts, title, byline, pub_date, section, snippet, body_state, "
                         "CASE WHEN %s <> '' THEN body_text END FROM articles" + where +
                         " ORDER BY pub_date DESC NULLS LAST, id LIMIT %s OFFSET %s",
                         [a["q"]] + args + [PER_PAGE, off]).fetchall()
    out = []
    for r in rows:
        out.append({"id": r[0], "site": r[1], "url": r[2], "ts": r[3], "title": r[4], "byline": r[5],
                    "date": r[6], "section": r[7], "state": r[9],
                    "passage": passage(r[10], a["q"]) if a["q"] and r[10] else (escape(r[8]) if r[8] else None)})
    return total, out


def qs(a, **over):
    d = {k: v for k, v in a.items() if v and k != "page"}
    d.update({k: v for k, v in over.items()})
    d = {k: ("1" if v is True else v) for k, v in d.items() if v}
    return urlencode(d)


app.jinja_env.globals["qs"] = qs


@app.route("/")
def index():
    a = args_from_request()
    f = facets()
    total, rows = run_query(a)
    pages = max(1, -(-total // PER_PAGE))
    pages = min(pages, 400)
    return render_template("index.html", a=a, f=f, total=total, rows=rows, pages=pages)


@app.route("/writers")
def writers():
    site = request.args.get("site", "")
    if site not in SITES:
        site = "stand"

    def q():
        with connect() as c:
            return c.execute("SELECT byline, count(*), min(pub_date), max(pub_date) FROM articles "
                             "WHERE site=%s AND byline IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 500", (site,)).fetchall()
    return render_template("writers.html", site=site, rows=cached(("w", site), 600, q), f=facets())


@app.route("/about")
def about():
    return render_template("about.html", f=facets())


@app.route("/healthz")
def healthz():
    try:
        return jsonify(status="ok", sites={k: v["total"] for k, v in facets()["sites"].items()})
    except Exception as e:  # noqa: BLE001
        return jsonify(status="error", error=str(e)), 500


@app.route("/sitemap.xml")
def sitemap():
    base = "https://wayback-labs.sf.archive.org/hk-news/"
    f = facets()
    urls = [base, base + "about", base + "writers"]
    for s in SITES:
        urls.append(base + "?site=" + s)
        urls.append(base + "writers?site=" + s)
        for y, _n in f["years"].get(s, []):
            urls.append(base + "?site=%s&amp;year=%d" % (s, y))
    body = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
        "".join("<url><loc>%s</loc></url>\n" % u for u in urls) + "</urlset>\n"
    return Response(body, mimetype="application/xml")


@app.errorhandler(404)
def nf(_e):
    if request.path.startswith(("/static/", "/api/")):
        return Response("", 404)
    prefix = request.headers.get("X-Forwarded-Prefix", "")
    if not re.fullmatch(r"/[A-Za-z0-9_-]*", prefix):
        prefix = ""
    return app.redirect(prefix + "/", 302)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8451")), threaded=True)
