# PENTO DINOS — 現在地（v1.0.0 ローカル完成）

## 2026-12-13 — 新規構築・全検証完了（push / TestFlight は未実施）

`PENTO BIRDS`（最新作）の設計・UI・導線・操作・設定・12言語・効果音/BGM/バイブ・文字サイズ・
プライバシーポリシー・オープニング・パーク・iOS構造をそのまま踏襲し、恐竜版として新規に構築した。

- **150種**（森29・草原35・水辺19・砂漠15・火山13・海29・夜10）と **465盤面**：
  150種 × EASY / NORMAL / HARD ＝ 450 ＋ 純ペントミノ15面。
- **難易度は3段階**：EASY 3〜5 / NORMAL 6〜10 / HARD 11〜15ピース。1面の上限は15ピース。
  盤面は 1.0 / 1.3 / 1.6 倍で大きくなる。`engine.js` は尖ったところから剥がすので、
  残りの恐竜が分裂しない。1ピースは最小3マス・**面平均の2倍以内**。
- **完全無料**：課金導線・ロック・価格表示はない。`config.js` の `plan: 'free'` が唯一のスイッチで、
  将来 `'pro'` に変えると種パック＋PRO導線を足せる形にしてある（`progression.js` も同じ前提）。
- **図鑑カード／パーク**：その恐竜の **HARD を実際にクリア**したときだけ、コレクションのカードと
  パークへの登場が解放される（`progression.js` の `cardUnlocked`）。図鑑の閲覧は全種無料。
- **ダイナソーパーク**：2400×1400 の絵地図に7環境。解放済みの恐竜が自分の環境に立つ。
  1本指スクロール・2本指ピンチ・タップで吹き出しとカード・環境チップでカメラが飛ぶ（`park2d.js`）。
- **ビジュアル**：150枚の図鑑カード（640×480・環境背景・陰影・鱗の質感）と、同じ原画からの
  透過切り抜き150枚。**盤面の形はカードの絵をラスタライズしたもの**なので、絵と盤面が食い違わない。
  第三者素材は不使用（`IMAGE_LEDGER.md`）。
- **12言語**：`locales.js` に新しいUI文言39件を10言語ぶん追加。`node test.cjs` が
  「アプリが使う文言が全言語にあるか」を検査する。
- **アイコン**：`images` で3案生成（T-REX頭部のピース／ピースで組んだ全身＋風景／骨格）。
  採用は**案1**（T-REX頭部のピース、2026-12-13 決定）で、1024/512/192/180 とスプラッシュを
  `python3 tools/make-icons.py assets/icon/candidate-1.png 0.07` で書き出し、iOS の AppIcon・Splash へ反映済み。

### 検証結果

- `node test.cjs` → **PASS**（150種・465盤面・7環境・12言語・無料プラン・画像・パーク配置）
  - 盤面のマス数 54〜459、ピース数 3〜15、全盤面で連結・被覆・正解配置・開始状態を確認
- `python3 tools/test_web.py` → **PASS 49 checks**（390×844・実タップ・実ピンチ）
  - 盤面のタップ配置・回転・戻す・ヒント・完成・カード解放・図鑑・コレクション・
    純ペントミノ・パーク（地図・ピンチ・チップ・タップでカード）・設定・12言語切替・保存復元
- `python3 tools/shots.py` → ホーム／遊ぶ／難易度／盤面／図鑑／詳細／コレクション／
  パーク／パークカード／設定／完成／オープニング のスクリーンショットを保存
- プレビュー一式は `downloads/pento-dinos-preview/`：
  - `pento-dinos-icons.png`（アイコン3案の比較）／`icon-option-1..3.png`（1024）／`icon-sizes.png`
  - `pento-dinos-screens.png`（ホーム・パズル・図鑑・パークの4画面）／`preview-home|game|book|park.png`
  - ほか `preview-intro|choose|detail|collection|settings|win|park-card.png`
- `python3 build.py` → 単体HTML `PENTO-DINOS-v1.0.0.html`（6.7MB）を生成し、
  file:// で起動・図鑑アート・パーク地図の表示を確認
- `npm run www` → `www/` 322ファイル・5.3MB

### まだやっていないこと

- **GitHubリポジトリ作成・push なし**（新規リポ `signlinkjp/pento-dinos-game` 未作成のため）
- **App Store Connect のアプリレコード作成・TestFlight 発火 なし**
  （Bundle ID `jp.signlink.PentoDinos` と配布プロファイル `PENTO DINOS App Store CI` は登録済み）
- 実機（トモアキさんのiPhone）での試遊はこれから。特にパークのピンチ操作と、
  HARD の盤面（最大 27×17 マス）の掴みやすさは実機で見てほしい。
- 商標・既存アプリとの名前被りは未調査（ストア提出前に App Store 検索で確認する）。
