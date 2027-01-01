# ジェネリックX

自分用のタイムライン: https://matsuissei.github.io/asakan/

| タブ | 中身 | Claude |
|---|---|---|
| 厳選 | Claude が毎朝選んだ記事と要約 | 必要 |
| 自動 | `feeds.json` の配信元から集めた新着 | 不要 |

「厳選」が3日以上更新されないと、最初に開くタブは「自動」に変わります。サイト追加に Claude は不要です。開いているタブに登録されます。
- 厳選: サイトの RSS から新着を毎朝5件まで。記事1本の URL も登録できる
- 自動: 送ったページにある記事の一覧を1日4回読む。見つからなければ登録一覧に「エラー」と出る

## 情報源を変える
GitHub で `feeds.json` を開き、鉛筆のマークで編集して保存すると、数分で反映されます。
- `k` は表示するタブ: `news` ニュース / `toushi` 投資 / `geino` 芸能 / `talk` 話題 / `blog` ブログ
- `url` は RSS の URL。はてなブログは末尾に `/feed`、note は `https://note.com/ユーザー名/rss`
- `ngwords` の言葉を見出しに含む記事は載りません

## 動かなくなったら
1. [Actions](https://github.com/matsuissei/asakan/actions) を開き、赤い × がないか見る。「This scheduled workflow is disabled」と出ていたら有効に戻す
2. 左の「自動タイムラインを更新する」→「Run workflow」で手動で動かす
3. 一部のサイトだけ止まったら、`auto.json` の先頭の `feeds` で `"ok": false` のものを探し、`feeds.json` の URL を直すか消す

## ファイル
- `index.html` 画面 / `news.json`, `days/` 厳選の記事 / `auto.json` 自動の記事 / `mine.json`, `sites.json` 追加したサイト
- `tools/auto.py` 自動の記事集め / `tools/add.py` サイト追加 / `tools/listing.py` ページから記事一覧を読む / `tools/images.py` 画像
