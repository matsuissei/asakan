"""feeds.json の配信元(RSS)から新着を集めて auto.json に足す。AI は使わない。GitHub Actions から動かす。"""
import concurrent.futures as cf
import datetime, json, os, sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(__file__))
from add import ADULT, NOW, feed, get, load

PER_FEED, KEEP = 20, 1000
SITES = {"anond.hatelabo.jp": "増田", "note.com": "note", "togetter.com": "Togetter", "speakerdeck.com": "Speaker Deck", "zenn.dev": "Zenn", "qiita.com": "Qiita"}


def key(d):
    """並べ替え用の日付。不明なときと未来の日付は今日として扱う"""
    today = NOW.strftime("%Y%m%d")
    try:
        y, m, a = map(int, d.split("/"))
        return min(f"{y:04}{m:02}{a:02}", today)
    except ValueError:
        return today


def fetch(f):
    try:
        raw, _, final = get(f["url"])
        got = feed(raw, final)
        return got[1][:PER_FEED] if got else "RSSとして読めません"
    except Exception as e:
        return f"{type(e).__name__}: {e}"[:120]


def main():
    conf, old = load("feeds.json", {}), load("auto.json", {"posts": []})
    ng, posts, seen, status = conf.get("ngwords", []), old["posts"], {p["url"] for p in old["posts"]}, []
    with cf.ThreadPoolExecutor(8) as ex:
        results = list(ex.map(fetch, conf["feeds"]))
    new = []
    for f, items in zip(conf["feeds"], results):
        ok = isinstance(items, list)
        status.append({"source": f["source"], "url": f["url"], "ok": ok, "note": f"{len(items)}件" if ok else items})
        for i in items if ok else []:
            if i["url"] in seen or ADULT.search(i["title"]) or any(w in i["title"] for w in ng):
                continue
            seen.add(i["url"])
            host = (urlsplit(i["url"]).hostname or "").removeprefix("www.")
            hatena = f["url"].startswith("https://b.hatena.ne.jp/")
            new.append({"k": f["k"], "source": SITES.get(host, host) if hatena else f["source"], "via": "はてな人気" if hatena else "",
                        "date": i["date"] or f"{NOW.year}/{NOW.month}/{NOW.day}", "title": i["title"], "sum": "", "url": i["url"]})
    posts = sorted(new + posts, key=lambda p: key(p["date"]), reverse=True)[:KEEP]
    with open("auto.json", "w", encoding="utf-8") as o:
        o.write(json.dumps({"updated": f"{NOW.year}年{NOW.month}月{NOW.day}日 {NOW.hour}時{NOW.minute:02}分", "feeds": status}, ensure_ascii=False)[:-1]
                + ', "posts":[\n' + ",\n".join(json.dumps(p, ensure_ascii=False) for p in posts) + "\n]}\n")
    print(len(new), "件追加")
    for s in status:
        print("OK " if s["ok"] else "NG ", s["source"], s["note"])


if __name__ == "__main__":
    main()
