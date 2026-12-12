# 画像の出典台帳

PENTO DINOS に入っている画像は、すべてこのプロジェクトのために新しく作ったものです。
第三者の写真・イラスト・3D素材・フォント画像は使っていません。

| 種類 | 点数 | 作り方 | 権利 |
|---|---|---|---|
| 図鑑カード `assets/dinos/*.webp` | 150 | `tools/dinos_art.py` がSVGで描画 → Chromiumでラスタライズ → 640×480 WebP | 自作（本プロジェクト） |
| パーク切り抜き `assets/cutouts/*.webp` | 150 | 同じ原画を透過のまま切り抜き | 自作 |
| パーク地図 `assets/park/dino-park.webp` | 1 | `tools/make-park.py` がSVGで描画 → 2400×1400 WebP | 自作 |
| パークミニマップ | 1 | 同上の縮小 | 自作 |
| アイコン原画 `assets/icon/candidate-1..3.png` | 3 | `images` コマンド（生成AI）で作成 | 生成物（第三者の著作物を含まない） |
| 採用アイコン `icon-1024/512/192/180.png` | 4 | `tools/make-icons.py` が採用案から書き出し | 同上 |
| スプラッシュ `assets/icon/splash-2732x2732*.png` | 3 | 同上（アイコン＋背景色） | 同上 |
| フォント `assets/fonts/mplus-rounded-*.woff2` | 2 | M PLUS Rounded 1c のサブセット | SIL Open Font License 1.1 |
| BGM `assets/audio/park-theme.mp3` | 1 | `music` コマンド（生成AI・インストゥルメンタル97秒） | 生成物 |

## 盤面シルエット

`data.js` の `shape` は、`assets/dinos/{id}.webp` と同じベクターを小さくラスタライズした
文字列（`tools/dino_shapes.json` 経由）。**盤面＝絵の形**であり、別の素材から作ったものではない。

## 生成AI素材の扱い

アイコンとBGMのみ生成AIによるものです。実在の人物・キャラクター・ブランド・既存作品を
指定しておらず、プロンプトにも含めていません。ストア提出時に必要なら、生成手段と日時を
この台帳に追記してください。
