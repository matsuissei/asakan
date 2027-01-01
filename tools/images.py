"""記事ページの og:image を調べて、JSON の img に書き込む。GitHub Actions から動かす。"""
import glob, html, json, re, sys, concurrent.futures as cf
from urllib.parse import urljoin
from urllib.request import Request, urlopen

# サイト共通の画像で、記事の中身と関係がないもの
SKIP = ("anond.hatelabo.jp/assets/",)

def find(text, base):
    for tag in re.findall(r"<meta\b[^>]*>", text, re.I):
        if re.search(r"""(?:property|name)\s*=\s*["']?(?:og:image|twitter:image)["'\s>]""", tag, re.I):
            m = re.search(r"""content\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag, re.I)
            if m:
                u = urljoin(base, html.unescape(m.group(1) or m.group(2) or "").strip())
                if u.startswith("https://") and not any(x in u for x in SKIP):
                    return u
    return ""

def get(url):
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; asakan-preview)"}), timeout=15) as r:
            return find(r.read(600_000).decode("utf-8", "ignore"), r.geturl())
    except Exception:
        return ""

def main():
    for path in sys.argv[1:] or ["news.json", *sorted(glob.glob("days/*.json"))]:
        data = json.load(open(path, encoding="utf-8"))
        todo = [p for p in data["posts"] if "img" not in p]
        if not todo:
            continue
        with cf.ThreadPoolExecutor(4) as ex:
            for p, img in zip(todo, ex.map(lambda p: get(p["url"]), todo)):
                p["img"] = img
        head = json.dumps({k: v for k, v in data.items() if k != "posts"}, ensure_ascii=False)[:-1]
        head += ", " if len(head) > 1 else ""
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + '"posts":[\n' + ",\n".join(json.dumps(p, ensure_ascii=False) for p in data["posts"]) + "\n]}\n")
        print(path, sum(bool(p["img"]) for p in todo), "/", len(todo))

if __name__ == "__main__":
    main()
