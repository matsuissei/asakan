# ジェネリックX

自分用のタイムライン: https://matsuissei.github.io/asakan/

- 普段は、Claude が毎朝選んだ記事と、追加したサイトの新着が出ます
- Claude の更新が3日以上止まると、`feeds.json` の配信元から自動で集めた記事に切り替わります（Claude は不要）
- 記事を左にスワイプすると消えます。下にスクロールすると出る「ここより上を消す」で、まとめて消せます。消した記録は端末ごとです

## 自動で集める記事の情報源を変える
GitHub で `feeds.json` を開き、鉛筆のマークで編集して保存すると、数分で反映されます。
- `k` は表示するタブ: `news` ニュース / `toushi` 投資 / `geino` 芸能 / `talk` 話題 / `blog` ブログ
- `url` は RSS の URL。はてなブログは末尾に `/feed`、note は `https://note.com/ユーザー名/rss`
- `ngwords` の言葉を見出しに含む記事は載りません

## 動かなくなったら
1. [Actions](https://github.com/matsuissei/asakan/actions) を開き、赤い × がないか見る。「This scheduled workflow is disabled」と出ていたら有効に戻す
2. 左の「自動タイムラインを更新する」→「Run workflow」で手動で動かす
3. 一部のサイトだけ止まったら、`auto.json` の先頭の `feeds` で `"ok": false` のものを探し、`feeds.json` の URL を直すか消す

## ファイル
- `index.html` 画面 / `news.json`, `days/` 毎朝の記事 / `auto.json` 自動の記事 / `mine.json`, `sites.json` 追加したサイト
- `tools/auto.py` 自動の記事集め / `tools/add.py` サイト追加 / `tools/listing.py` ページから記事一覧を読む / `tools/images.py` 画像
