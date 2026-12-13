# PENTO DINOS

世界の恐竜・古生物 **150種** を組み立てる、ペントミノパズル＋図鑑＋ダイナソーパーク。
T-MAKS（Sign Link）の PENTO シリーズ新作。`PENTO BIRDS` / `PENTO VEHICLES` / `PENTO ATLAS` /
`PENTO DOGS` / `PENTO CATS` と同じ系統のUI・導線・操作・設定をそのまま受け継いでいます。

- 収録：**150種**（森29・草原35・水辺19・砂漠15・火山13・海29・夜10）
- 盤面：**465**（150種 × EASY / NORMAL / HARD ＝ 450 ＋ 純ペントミノ15面）
- 難易度：**1面あたり最大15ピース**。EASY 3〜5 → NORMAL 6〜10 → HARD 11〜15ピース。
  盤面は拡大率（1.0 / 1.3 / 1.6）で大きくなり、ピース数と大きさの両方で段階を付ける（`engine.js`）
- 言語：**12言語**（日本語・英語・簡体中文・繁體中文・한국어・Español・Português・Français・Deutsch・Italiano・ไทย・Bahasa Indonesia）
- 料金：**完全無料**。全465面・図鑑・パークを最初から遊べる。課金導線も価格表示もない
  （将来のPRO化は `config.js` の `plan` 1か所で切り替えられる形で残している）
- 図鑑：**1ページ16種**のページ送り。環境フィルター、お気に入り、体長・体重・時代・食性・生息地のデータ付き。
  写真は **Wikimedia Commons の実写**（骨格標本・化石・博物館展示）で、CC0／パブリックドメイン／CC BY、
  代替のない11点のみCC BY-SA。撮影者・ライセンス・SHA-256は `IMAGE_LEDGER_PHOTOS.md` とアプリ内の
  「写真クレジット」に記載
- コレクション：**オリジナルの2Dカラー切り抜き**。HARDクリアで色がつき、未獲得はグレースケール
- ダイナソーパーク：**Three.js の3Dの島**。海・水辺・森・草原・砂漠・火山（溶岩と煙）・夜の森の7環境に、
  解放した恐竜が2D切り抜きのビルボードとして立つ。1本指で回転、2本指でパン／ピンチ、恐竜タップでカード、
  環境チップでカメラが飛ぶ
- 通信：なし。進行状況は端末内（localStorage キー `pento-dinos-v1`）に保存
- 対象：iOS（Capacitor 8 / `jp.signlink.PentoDinos`）＋ Web（`www/`、GitHub Pages 直下）

## 中身

| ファイル | 役割 |
|---|---|
| `index.html` | 画面の骨格（ヘッダー・`<main>`・下部ナビ） |
| `style.css` | 配色・レイアウト・セーフエリア・パーク・オープニング |
| `config.js` | ブランド・保存キー・**料金プランのフラグ**（free / pro）・カード解放レベル |
| `data.js` | 150種（日本語/英語名・解説・体長・体重・時代・食性・生息地・シルエット） |
| `engine.js` | 盤面生成（シルエットの拡大・ピース分割）・回転・反転・判定・ピース上限 |
| `pure.js` | 純ペントミノ15面（12種を各1個・60マス）の正解配置 |
| `locales.js` | 12言語のUI文言カタログ（英語キー → 10言語） |
| `progression.js` | 進行ルール（全盤面無料・カード／パークの解放条件） |
| `park-data.js` | （旧2Dパークの座標データ。現在は未使用） |
| `park2d.js` | （旧2Dパーク。現在は未使用） |
| `park3d.js` | 3Dパーク（Three.js・島の地形・7環境・火山の溶岩と煙・恐竜のビルボード・カメラ操作） |
| `photo-credits.js` | 150枚の写真の撮影者・ライセンス・出典・SHA-256（`tools/fetch_photos.py` が生成） |
| `app.js` | 画面遷移・ドラッグ＆タップ配置・保存・図鑑・パーク・オープニング |
| `assets/photos/*.webp` | 図鑑の実写写真150枚（640×480・4:3） |
| `assets/dinos/*.webp` | オリジナルの図鑑カード150枚（現在は未使用・原画として保持） |
| `assets/cutouts/*.webp` | パーク用の透過切り抜き150枚（同じ原画から生成） |
| `assets/vendor/three.min.js` | Three.js r149（3Dパーク用） |
| `assets/fonts/` | 丸ゴシック M PLUS Rounded 1c のサブセット（SIL OFL） |
| `assets/audio/park-theme.mp3` | パークのBGM（ループ・音量16%） |
| `assets/icon/` | アイコン原画3案・採用案の1024とスプラッシュ |
| `tools/dinos_art.py` | 150種のイラストと盤面シルエットを生成（SVG→WebP） |
| `tools/dinos_specs.py` | 家族ごとの描画テンプレート |
| `tools/dinos_list.py` / `dinos_list2.py` | 150種の図鑑データと絵のレシピ（唯一の原データ） |
| `tools/make-data.py` | 種データ → `data.js` |
| `tools/make-park.py` | （旧2Dパークの地図生成。現在は未使用） |
| `tools/fetch_photos.py` | Wikimedia Commons から実写を取得 → WebP化 → `photo-credits.js`／台帳 |
| `tools/photos_preview.py` | 候補写真のコンタクトシート（人の目で選ぶため） |
| `tools/make-icons.py` | アイコン原画 → 1024 / 512 / 192 / 180 とスプラッシュ |
| `tools/make-www.mjs` | リポジトリ直下 → `www/`（iOS が読む場所）を作る |
| `tools/shots.py` | 390×844 の実画面スクリーンショット（レビュー用） |
| `tools/test_web.py` | iPhoneサイズの Playwright E2E（実タップ・ピンチ） |
| `build.py` | 画像を埋め込んだ単体HTML `PENTO-DINOS-v1.0.0.html` を作る |
| `ios/` | Capacitor iOS プロジェクト（`jp.signlink.PentoDinos`） |
| `PARK_DESIGN.md` / `IMAGE_LEDGER.md` / `EXPANSION_PLAN.md` | パーク設計・画像の出典・収録計画 |

## ローカルでの動かし方

```sh
npm ci
npm run www            # www/ を作る
npm run serve          # http://localhost:8080/ でブラウザ確認
npm test               # 150種・465盤面・最大15ピース・解放条件・12言語・画像・パーク
python3 build.py       # 単体HTML（イラスト・地図・BGMを埋め込み）を書き出す
LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/test_web.py   # Playwright E2E
npx cap sync ios       # www/ を ios/App/App/public へ
```

`npx` が `uv_os_get_passwd` で落ちる環境では
`node -r ./tools/cap-shim.cjs node_modules/@capacitor/cli/bin/capacitor sync ios` を使います。

## 盤面の作り

`data.js` の `shape` は、`assets/dinos/{id}.webp` と同じ絵を小さくラスタライズしたものです
（`tools/dinos_art.py` の `grid_from_png`）。つまり**盤面はその恐竜のシルエットそのもの**で、
絵と盤面が食い違うことはありません。

- シルエットを難易度の倍率（1.0 / 1.3 / 1.6）で拡大してマス目にする
- 分割は「残りの形の尖ったところから剥がす」方式。首や足のような細い部分が裂けないよう、
  裂けそうなときはそのローブごとピースが引き取る（`engine.js`）
- 1ピースは最小3マス、**面の平均の2倍を超えない**。1面のピースは最大15個
- どの盤面も、正解配置で全マスがちょうど埋まり、開始状態では解けていないことを `test.cjs` が確認

## 絵について

150種のイラストは、`tools/dinos_list*.py` の数値（体の大きさ・首の長さ・頭・尾・脚・色・
板や帆や角などの飾り）から `tools/dinos_art.py` がSVGで描き、Chromiumでラスタライズしたものです。
第三者の写真・素材・著作物は一切使っていません。系譜・時代・食性などの記述は一般的な文献の
範囲で、単一の数字で断言できないものは概数として扱っています。
