"""ページの HTML から記事一覧(見出しとリンク)を取り出す。RSS がなくても使える。"""
import re
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urldefrag, urljoin, urlsplit

SKIP = {"nav", "header", "footer", "aside", "script", "style", "noscript", "form"}
HEAD = {"h1", "h2", "h3", "h4"}
NOT_TITLE = re.compile(r"^(続きを読む|もっと読む|もっと見る|read more|コメント.*|次へ.*|前へ.*|\d+|[\d/.\-: 年月日]+)$", re.I)


class Links(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.out, self.skip, self.head, self.a = base, [], 0, 0, None

    def handle_starttag(self, t, attrs):
        d = dict(attrs)
        if t in SKIP:
            # 記事ごとの <header> は見出しを含むので読み飛ばさない
            self.skip += t != "header"
        elif t in HEAD:
            self.head += 1
        elif t == "a" and d.get("href") and not self.skip:
            self.a = {"href": d["href"], "text": [], "alt": d.get("title") or "", "head": self.head > 0}
        elif t == "img" and self.a and not self.a["alt"]:
            self.a["alt"] = d.get("alt") or ""
        if self.a and t in HEAD:
            self.a["head"] = True

    def handle_endtag(self, t):
        if t in SKIP:
            self.skip = max(0, self.skip - (t != "header"))
        elif t in HEAD:
            self.head = max(0, self.head - 1)
        elif t == "a" and self.a:
            a, self.a = self.a, None
            text = re.sub(r"\s+", " ", "".join(a["text"])).strip()
            self.out.append((a["href"], text or a["alt"].strip(), a["head"]))

    def handle_data(self, s):
        if self.a:
            self.a["text"].append(s)


GUIDE = re.compile(r"特定商取引|プライバシー|利用規約|お問い?合わ?せ|運営会社|会社概要|情報収集|ログイン|会員登録|^.{0,12}(ページ|一覧)へ$|はげます会|ヘルプ|サイトマップ|広告掲載")


def weak(items):
    """件数が少なく題名も短いときは、記事の一覧ではなく案内リンクの可能性が高い"""
    return len(items) < 5 or sum(len(i["title"]) for i in items) / len(items) < 12


def shape(u):
    """同じ型の URL をまとめるための形。/archives/123.html → /archives/*.html"""
    seg = [s for s in u.path.split("/") if s]
    out = ["N" if re.fullmatch(r"\d+", s) else s for s in seg]
    if out:
        ext = re.search(r"\.\w{2,5}$", seg[-1])
        out[-1] = "*" + (ext.group(0) if ext else "")
    q = "&".join(sorted(k for k, v in parse_qsl(u.query) if re.search(r"\d", v)))
    return "/".join(out) + ("?" + q if q else "")


def articles(text, base):
    p = Links(base)
    p.feed(text)
    host, me, groups = urlsplit(base).hostname, urldefrag(base)[0].rstrip("/"), defaultdict(dict)
    for href, title, head in p.out:
        url = urldefrag(urljoin(base, href.strip()))[0]
        u = urlsplit(url)
        if u.scheme not in ("http", "https") or u.hostname != host or url.rstrip("/") == me or not u.path.strip("/") + u.query:
            continue
        if re.search(r"/(tag|tags|category|categories|author|page|search|login|about|contact|privacy)(/|$)", u.path, re.I):
            continue
        if NOT_TITLE.match(title) or GUIDE.search(title) or len(title) < 6:
            title = ""
        g = groups[shape(u)]
        old = g.get(url, ("", False))
        # 見出しの中のリンクを優先し、同じ条件なら長い方を題名にする
        g[url] = max(old, (title, head), key=lambda x: (bool(x[0]), x[1], len(x[0])))
    best, score = [], 0
    for g in groups.values():
        items = [{"title": t[:160], "url": u, "date": ""} for u, (t, _) in g.items() if t]
        s = sum(min(len(t), 40) * (3 if h else 1) for t, h in g.values() if t)
        if len(items) >= 3 and s > score:
            best, score = items, s
    return best
