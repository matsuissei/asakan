"""追加欄から届いた依頼を処理して、登録サイトの新着を mine.json に足す。GitHub Actions から動かす。
使い方: TITLE="追加 https://..." python3 tools/add.py  /  python3 tools/add.py (全サイトの新着だけ取る)"""
import datetime, html, json, os, re, sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0, os.path.dirname(__file__))
from images import find
from listing import articles, weak

JST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(JST)
PER_SITE, KEEP = {"auto": 20}, 1000  # 「自動」は1回20件、そのほかは5件まで
# 性的な内容を表す言葉。職業名(WORK)だけでは止めない。AV女優の日常ブログなどは載せられる
ADULT = re.compile(r"アダルト|エロ(?!イカ|ール)|無修正|18禁|FANZA|MGS動画|成人向け|熟女|巨乳|爆乳|中出し|素人ナンパ|ハメ撮り|porn|hentai|xvideos|\bjav\b", re.I)
WORK = re.compile(r"AV女優|AV男優|セクシー女優|AVデビュー", re.I)
RATING = re.compile(r"RTA-5042-1996-1400-1577-RTA|name=[\"']rating[\"'][^>]*content=[\"'](?:adult|mature|restricted)", re.I)


def get(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; asakan-reader)"}), timeout=20) as r:
        raw, final, cs = r.read(3_000_000), r.geturl(), r.headers.get_content_charset()
    if not cs:
        m = re.search(rb"(?:charset|encoding)=[\"']?([\w-]+)", raw[:3000])
        cs = m.group(1).decode() if m else "utf-8"
    try:
        return raw, raw.decode(cs, "ignore"), final
    except LookupError:
        return raw, raw.decode("utf-8", "ignore"), final


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def attr(tag, name):
    m = re.search(name + r"\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", tag, re.I)
    return html.unescape(next((g for g in m.groups() if g), "")) if m else ""


def meta(text, key):
    for t in re.findall(r"<meta\b[^>]*>", text, re.I):
        if key in (attr(t, "property").lower(), attr(t, "name").lower()):
            return clean(attr(t, "content"))
    return ""


def title_of(text):
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
    return clean(m.group(1)) if m else ""


def day(s):
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.datetime.fromisoformat((s or "").strip().replace("Z", "+00:00"))
        except ValueError:
            return ""
    if d.tzinfo:
        d = d.astimezone(JST)
    return f"{d.year}/{d.month}/{d.day}"


def feed(raw, base):
    """RSS / Atom を読み、(サイト名, 記事の一覧) を返す。フィードでなければ None"""
    try:
        root = ET.fromstring(raw.lstrip())
    except ET.ParseError:
        return None
    tag = lambda e: e.tag.rsplit("}", 1)[-1].lower()
    if tag(root) not in ("rss", "feed", "rdf"):
        return None
    name, out = "", []
    for e in root.iter():
        if tag(e) in ("channel", "feed") and not name:
            name = next((clean(c.text) for c in e if tag(c) == "title"), "")
        if tag(e) in ("item", "entry"):
            f = {"title": "", "url": "", "date": ""}
            for c in e:
                t = tag(c)
                if t == "title":
                    f["title"] = clean("".join(c.itertext()))
                elif t == "link" and (not f["url"] or c.get("rel") == "alternate"):
                    f["url"] = urljoin(base, (c.get("href") or c.text or "").strip())
                elif t in ("pubdate", "date", "published") or (t == "updated" and not f["date"]):
                    f["date"] = day(c.text)
            if f["title"] and re.match(r"https?://", f["url"]):
                out.append(f)
    return name, out


def sexual(name, desc="", url="", text="", items=()):
    """アダルト中心のサイトか。名前・URL・成人向けの目印・見出しの割合で見る"""
    top = [i["title"] for i in items[:10]]
    hit, work = sum(bool(ADULT.search(t)) for t in top), sum(bool(ADULT.search(t) or WORK.search(t)) for t in top)
    return bool(ADULT.search(f"{name} {url}") or RATING.search(text)
                or len({m.lower() for m in ADULT.findall(desc)}) >= 2
                or hit >= 3 or (len(top) >= 3 and work * 2 >= len(top)))


def look(url):
    """URL を開き、{name, feed, items} を返す。items はフィードの記事か、そのページ自身"""
    raw, text, final = get(url)
    got = feed(raw, final)
    if got:
        return {"name": got[0], "feed": final, "items": got[1], "adult": sexual(got[0], items=got[1])}
    name = meta(text, "og:site_name") or title_of(text) or urlsplit(final).hostname
    head = title_of(text) + " " + meta(text, "og:site_name")
    res = {"name": name, "feed": "", "items": [], "adult": sexual(head, meta(text, "description"), final, text)}
    page = {"title": meta(text, "og:title") or title_of(text) or final, "url": final,
            "date": day(meta(text, "article:published_time")), "img": find(text, final)}
    path = urlsplit(final).path.strip("/")
    if path and meta(text, "og:type") == "article":
        return {**res, "items": [page]}
    links = [urljoin(final, attr(t, "href")) for t in re.findall(r"<link\b[^>]*>", text, re.I)
             if re.search(r"application/(?:rss|atom)\+xml", t, re.I)]
    links = [u for u in links if "comment" not in u.lower()]
    for u in links[:2] + [urljoin(final.rstrip("/") + "/", p) for p in ("feed", "rss", "index.xml")]:
        try:
            r2, _, f2 = get(u)
            got = feed(r2, f2)
        except Exception:
            continue
        if got and got[1]:
            return {**res, "name": got[0] or name, "feed": f2, "items": got[1]}
    return {**res, "items": [page]}


def look_list(url):
    """「自動」タブ用。送られた URL のページにある記事一覧を読む。なければ RSS を探す"""
    raw, text, final = get(url)
    got = feed(raw, final)
    if got:
        return {"name": got[0], "feed": "", "items": got[1], "adult": sexual(got[0], items=got[1])}
    head = title_of(text) + " " + meta(text, "og:site_name")
    res = {"name": meta(text, "og:site_name") or title_of(text) or urlsplit(final).hostname, "feed": "",
           "items": articles(text, final), "adult": sexual(head, meta(text, "description"), final, text)}
    if weak(res["items"]) and not res["adult"]:
        r = look(url)  # RSS があればそちらを使う。なければ、題名が記事らしいときだけ残す
        few = res["items"] if sum(len(i["title"]) for i in res["items"]) >= 15 * max(1, len(res["items"])) else []
        res["items"] = r["items"] if r["feed"] else few
    return res


def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except FileNotFoundError:
        return d


def main():
    sites, mine = load("sites.json", []), load("mine.json", {"posts": []})
    seen, stamp, msg = {(p.get("tab", ""), p["url"]) for p in mine["posts"]}, f"{NOW.month}/{NOW.day}", ""
    m = re.match(r"\s*(自動)?(追加|削除)\s*(https?://\S+)\s*$", os.environ.get("TITLE", ""))
    if os.environ.get("TITLE") and not m:
        return "URLを読み取れませんでした。ページの追加欄からもう一度送ってください。"
    only = os.environ.get("ONLY", "")
    # tab がない登録は、分ける前に登録したもの。両方のタブに出す
    targets = [s for s in sites if (s.get("feed") or (s.get("tab") == "auto" and s.get("ok"))) and (not only or s.get("tab") == only)]
    if m:
        url, tab = m.group(3).split("#")[0], "auto" if m.group(1) else "sel"
        same = lambda x, k: x.get(k) == url and (x.get("tab", "") == tab or ("tab" not in x and tab == "sel"))
        old = next((s for s in sites if same(s, "url")), None)
        if m.group(2) == "削除":
            sites = [s for s in sites if not same(s, "url")]
            mine["posts"] = [p for p in mine["posts"] if not same(p, "site")]
            targets, msg = [], "削除しました。"
        else:
            if not old:
                old = {"url": url, "tab": tab, "added": NOW.date().isoformat()}
                sites.insert(0, old)
            targets = [old]
    new = []
    for s in targets:
        t, is_auto = s.get("tab", ""), s.get("tab") == "auto"
        try:
            r = look_list(s["url"]) if is_auto else look(s.get("feed") or s["url"])
            bad = r["adult"] or sexual(r["name"], items=r["items"])
            if bad:
                s["note"], s["feed"], s["ok"] = "アダルト系のため対象外です", "", False
                continue
            if is_auto and not r["items"]:
                s["note"] = "エラー: 記事の一覧が見つかりませんでした"
                continue
            s["ok"] = True
            s["name"], s["feed"] = s.get("name") or r["name"][:60], r["feed"]
            items = [i for i in r["items"] if (t, i["url"]) not in seen and not ADULT.search(i["title"])][:PER_SITE.get(t, 5)]
            for i in items:
                seen.add((t, i["url"]))
                new.append({"k": "mine", "source": s["name"], "via": "", "sum": "", "site": s["url"], **({"tab": t} if t else {}),
                            "at": f"{NOW.year}/{NOW.month}/{NOW.day}", **i})
            s["note"] = f"{stamp} に{len(items)}件追加" if items else f"{stamp} 新着なし"
            if not r["feed"] and not is_auto:
                s["note"] = "このページを1件追加済み"
        except Exception as e:
            s["note"] = f"{stamp} 読み込めませんでした"
            print("error", s["url"], type(e).__name__, e, file=sys.stderr)
    if m and not msg:
        msg = targets[0]["note"]
    mine["posts"] = (new + mine["posts"])[:KEEP]
    for p, d in (("sites.json", sites), ("mine.json", mine)):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    return msg or f"{len(new)}件追加"


if __name__ == "__main__":
    out = main()
    print(out)
    if os.environ.get("RESULT"):
        open(os.environ["RESULT"], "w", encoding="utf-8").write(out)
