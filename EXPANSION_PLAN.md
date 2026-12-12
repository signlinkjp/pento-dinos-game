# 収益化と拡張の設計

## いまの状態

- `config.js` の `plan: 'free'`。全150種・465面・図鑑・パークが無料。価格表示もロックもない。
- 課金の実装（`pro.js` 相当）は**入れていない**。入れる場所だけ用意してある。

## PRO に切り替えるとき

1. `config.js` の `plan` を `'pro'` にする（`freeBoards: false` にする場合は `progression.js` の
   `levelUnlocked()` を「EASY は無料、NORMAL/HARD は購入後」に変える）。
2. `pro.js`（PENTO BIRDS / VEHICLES と同じ StoreKit 2 ブリッジ）を戻し、`index.html` で読み込む。
3. `config.js` の `proProductId`（`jp.signlink.PentoDinos.pro`）を App Store Connect の
   非消耗型IAPとして登録する。
4. 設定画面に「プラン」セクション（`pro-owned` の文言）を、無料時は「完全無料」、
   PRO時は購入ボタンに差し替える。**画面はすでに分岐できる形で残してある**。
5. `test.cjs` の `plan is free` の検査を、選んだプランに合わせて切り替える。

## 種の追加

1. `tools/dinos_list.py` か `dinos_list2.py` に、家族テンプレート（`thero` / `sauropod` /
   `cerato` / `stego` / `ankylo` / `ornitho` / `pachy` / `ptero` / `marine` / `turtle` /
   `fish` / `shell` / `sailback`）で1件足す。
2. `python3 tools/dinos_art.py --ids <id> --cards` でカードと切り抜きとシルエットを作る。
3. `python3 tools/make-data.py` → `data.js` 更新。
4. `python3 tools/make-park.py` → 立ち位置を再計算（地図も再生成）。
5. `node test.cjs` と `python3 tools/test_web.py` を通す。

種数を増やすと1ページ16種のページ数と、パークの立ち位置が自動で増える。
難易度を4段階に増やす場合は `engine.js` の `LEVELS` / `SCALES` / `PIECE_BANDS` の3つを伸ばす
（1面15ピースの上限は維持）。ただし `app.js` の `HARD_INDEX` と `config.js` の
`cardUnlockLevel` も合わせる。

## シリーズ展開

PENTO BIRDS と同じく、T-maks Game Box へは `PENTO-DINOS-v1.0.0.html`（単体HTML）を
そのまま組み込める。画像・地図・BGMは data URL で埋め込み済み。
