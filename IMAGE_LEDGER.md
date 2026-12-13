# 画像の出典台帳

PENTO DINOS に入っている画像は、**図鑑の実写写真（第三者素材）**と、**このプロジェクトのために作った
オリジナル素材**の2種類です。

## 図鑑の実写写真（150点）

- `assets/photos/*.webp` … **149種は Wikimedia Commons の実写**（骨格標本・化石・博物館の復元モデル／ジオラマ）。
  1種（ノドサウルス）は自由ライセンスの実写が存在しないため、O.C. Marsh の骨格図（パブリックドメイン）。
- ライセンス内訳：CC0 49・CC BY 2.0 44・Public domain 17・CC BY 4.0 16・CC BY 3.0 11・CC BY 2.5 2（計139）、
  **CC BY-SA 11**（2.0=3／3.0=4／4.0=4。商用利用可・撮影者表示）。
- NC・ND・権利不明・GFDL のファイルは取得段階で除外している。
- 詳細（種・学名・ファイル・ライセンス・撮影者・出典URL・SHA-256）は
  **`IMAGE_LEDGER_PHOTOS.md`** と **`IMAGE_LEDGER.csv`**、アプリ内の「図鑑 → 写真クレジット」。
- 加工：長辺1400pxのサムネイル取得 → 4:3にセンタークロップ → 640×480 WebP (q74)。改変はこのトリミングのみ。
- 取得・台帳生成：`python3 tools/fetch_photos.py candidates|build|credits`
  （人の目で選び直した種は `tools/photos/choices.json` に固定）
- **CC BY-SA 11点の種**：テリジノサウルス、ミラガイア、ガストニア、ケティオサウルス、アンキサウルス、
  シャントゥンゴサウルス、ハツェゴプテリクス、アンハングエラ、アベリサウルス、イー・チー、サウロペルタ。
  同一条件ライセンスを避けたい場合は、この11種をイラストへ戻すか代替写真に差し替える。

## オリジナル素材

| 種類 | 点数 | 作り方 | 権利 |
|---|---|---|---|
| パーク切り抜き `assets/cutouts/*.webp` | 150 | `tools/dinos_art.py` がSVGで描画 → 透過WebP | 自作（本プロジェクト） |
| 図鑑カード `assets/dinos/*.webp` | 150 | 同上（現在は未使用・原画として保持） | 自作 |
| アイコン原画 `assets/icon/candidate-1..3.png` | 3 | `images` コマンド（生成AI）で作成 | 生成物（第三者の著作物を含まない） |
| 採用アイコン `icon-1024/512/192/180.png` | 4 | `tools/make-icons.py` が採用案から書き出し | 同上 |
| スプラッシュ `assets/icon/splash-2732x2732*.png` | 3 | 同上 | 同上 |
| フォント `assets/fonts/mplus-rounded-*.woff2` | 2 | M PLUS Rounded 1c のサブセット | SIL Open Font License 1.1 |
| BGM `assets/audio/park-theme.mp3` | 1 | `music` コマンド（生成AI・インストラクタル97秒） | 生成物 |
| Three.js `assets/vendor/three.min.js` | 1 | ライブラリ同梱 | MIT License |

## 盤面シルエット

`data.js` の `shape` は、`assets/dinos/{id}.webp` と同じベクターを小さくラスタライズした文字列
（`tools/dino_shapes.json` 経由）。**盤面＝オリジナル原画の形**であり、写真から作ったものではない。

## 生成AI素材の扱い

アイコンとBGMのみ生成AIによるものです。実在の人物・キャラクター・ブランド・既存作品を指定しておらず、
プロンプトにも含めていません。
