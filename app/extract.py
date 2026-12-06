"""Read title, writer, date and text out of an archived page, one rule set per site.

Rules were written from real Wayback copies of each site (2026-12-06):
  apple    Arc "Fusion" page: the whole story is JSON in `Fusion.globalContent=`
  stand    <div class="article-content"> plus schema.org JSON-LD (writer, date)
  citizen  <h1 class="article-title">, <div class="article-info">撰文: NAME | 發佈日期: DD.MM.YY
"""
import re
import json
import html as _html
import datetime

from common import clean_byline

_TAG = re.compile(r"<[^>]+>")
_DROP = re.compile(r"(?is)<(script|style|noscript|iframe|form|svg)[^>]*>.*?</\1>")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(s):
    s = _TAG.sub(" ", _DROP.sub(" ", s or ""))
    s = _html.unescape(s)
    s = _TAG.sub(" ", s)
    s = _CTRL.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def paragraphs(fragment):
    out = []
    for m in re.findall(r"(?is)<(?:p|li)[^>]*>(.*?)</(?:p|li)>", _DROP.sub(" ", fragment)):
        t = clean(m)
        if t and not re.fullmatch(r"[\s\W]*", t):
            out.append(t)
    if not out:
        t = clean(re.sub(r"(?i)<br\s*/?>", " ", fragment))
        if len(t) > 30:
            out = [t]
    return out


def meta(h, name):
    m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*content=(["\'])(.*?)\1' % re.escape(name), h, re.I | re.S)
    return _html.unescape(m.group(2)).strip() if m else None


def ok_date(s):
    try:
        d = datetime.date.fromisoformat(s)
        return d if 1995 <= d.year <= 2027 else None
    except Exception:
        return None


def apple(h):
    r = {"title": None, "byline": None, "pub_date": None, "body": ""}
    i = h.find("Fusion.globalContent=")
    if i >= 0:
        try:
            o, _ = json.JSONDecoder().raw_decode(h[i + len("Fusion.globalContent="):])
        except ValueError:
            o = None
        if o:
            hl = o.get("headlines") or {}
            r["title"] = clean(hl.get("basic")) or None
            pd = o.get("display_date") or o.get("first_publish_date") or ""
            try:   # Hong Kong date = UTC + 8 hours
                t = datetime.datetime.fromisoformat(pd.replace("Z", "+00:00")) + datetime.timedelta(hours=8)
                r["pub_date"] = ok_date(t.date().isoformat())
            except Exception:
                pass
            by = [clean_byline(b.get("name")) for b in ((o.get("credits") or {}).get("by") or []) if isinstance(b, dict)]
            by = list(dict.fromkeys(b for b in by if b))
            r["byline"] = "、".join(by) or None
            parts = []
            for e in o.get("content_elements") or []:
                if e.get("type") in ("text", "header", "quote", "raw_html") and e.get("content"):
                    t = clean(e["content"])
                    if t:
                        parts.append(t)
            r["body"] = "\n\n".join(parts)
    if not r["title"]:
        t = meta(h, "og:title")
        r["title"] = t
    if not r["body"]:
        d = meta(h, "description")
        r["body"] = ""
        r["snippet_only"] = d
    return r


def stand(h):
    r = {"title": None, "byline": None, "pub_date": None, "body": ""}
    og = meta(h, "og:title") or ""
    parts = [p.strip() for p in og.split(" | ")]
    if parts and parts[-1] == "立場新聞":
        parts = parts[:-1]
    if len(parts) >= 2:
        r["byline"] = clean_byline(parts[-1])
        r["title"] = " | ".join(parts[:-1])
    else:
        r["title"] = parts[0] if parts and parts[0] else None
    m = re.search(r'"author"\s*:\s*\{[^}]*"name"\s*:\s*"([^"]+)"', h)
    if m:
        r["byline"] = clean_byline(m.group(1)) or r["byline"]
    m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', h)
    if m:
        r["pub_date"] = ok_date(m.group(1))
    i = h.find('class="article-content"')
    if i >= 0:
        frag = h[i:]
        cut = re.search(r'class="(?:article-comments|article-footer|article-share|related|article-tags)', frag[20:])
        if cut:
            frag = frag[:cut.start() + 20]
        r["body"] = "\n\n".join(paragraphs(frag))
    if not r["body"]:   # the late-2021 Next.js template
        j = h.find('class="ArticleContent_articleContent__')
        if j >= 0:
            frag = h[j:]
            cut = re.search(r'ArticleShareWidget|ArticleDetail_postComment|ArticleTags|RelatedArticle', frag[40:])
            if cut:
                frag = frag[:cut.start() + 40]
            r["body"] = "\n\n".join(paragraphs(frag))
    if not r["pub_date"]:
        m = re.search(r'publishedDate[^>]*>\s*(\d{4})/(\d{2})/(\d{2})', h)
        if m:
            r["pub_date"] = ok_date("%s-%s-%s" % m.groups())
    if not r["title"]:
        r["title"] = clean((re.search(r"<title>(.*?)</title>", h, re.S) or [None, ""])[1]) or None
    return r


def citizen(h):
    r = {"title": None, "byline": None, "pub_date": None, "body": ""}
    m = re.search(r'(?is)<h1[^>]*class="[^"]*article-title[^"]*"[^>]*>(.*?)</h1>', h)
    if m:
        r["title"] = clean(m.group(1)) or None
    if not r["title"]:
        t = meta(h, "og:title") or ""
        r["title"] = re.sub(r"^眾新聞\s*[|\-｜]\s*", "", t) or None
    m = re.search(r'(?is)class="article-info"[^>]*>(.*?)</div>', h)
    if m:
        info = clean(m.group(1))
        mb = re.search(r"(?:撰文|文|記者)\s*[:：]\s*(.+?)\s*(?:\||｜|發佈日期|$)", info)
        if mb:
            r["byline"] = clean_byline(mb.group(1))
        md = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{2,4})", info)
        if md:
            dd, mm, yy = md.groups()
            yy = int(yy) + (2000 if len(yy) == 2 else 0)
            r["pub_date"] = ok_date("%04d-%02d-%02d" % (yy, int(mm), int(dd)))
    i = h.find('class="article-content"')
    if i >= 0:
        frag = h[i:]
        cut = re.search(r'<h2 class="hidden"|class="article-letterleg"|class="article-block', frag[20:])
        if cut:
            frag = frag[:cut.start() + 20]
        r["body"] = "\n\n".join(paragraphs(frag))
    return r


EXTRACT = {"apple": apple, "stand": stand, "citizen": citizen}
