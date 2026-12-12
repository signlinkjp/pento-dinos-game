# iOS（Capacitor 8）

- Bundle ID: `jp.signlink.PentoDinos`（ASC 登録済み: id `592LXQZ25D` / seed `TGBNH8WJV6` / UNIVERSAL、2026-12-13）
- 配布プロファイル: `PENTO DINOS App Store CI`（id `F52YL8YLHZ` / UUID `5f9ef28d-1740-40a0-84e5-cbf227626e4c`、IOS_APP_STORE、証明書 `9NQH4S4YRU`）
- 表示名: `PENTO DINOS`
- Web の実体: `www/`（`npm run www` で生成）→ `ios/App/App/public` へ `cap sync`
- プロジェクト: `ios/App/App.xcodeproj`（Capacitor 8.6.2 / SPM）
- 背景色: `#f4efe4`、`contentInset: never`

## はじめての同期

```sh
npm ci
npm run www
node -r ./tools/cap-shim.cjs node_modules/@capacitor/cli/bin/capacitor sync ios
```

## アイコンとスプラッシュ

採用は**案1**（`assets/icon/candidate-1.png`、T-REX 頭部のピース）。
`python3 tools/make-icons.py assets/icon/candidate-1.png 0.07` を実行すると、
`icon-1024.png` / `icon-512.png` / `icon-192.png` / `icon-180.png` と
`splash-2732x2732*.png` が書き出される（第2引数は片側の切り落とし率。案1は 0.07、枠付きの案2・3は 0.085）。
Xcode のアセットカタログへは `Assets.xcassets/AppIcon.appiconset`（`AppIcon-512@2x.png`）と
`Splash.imageset` にコピーする。

## 提出前チェック

- `node test.cjs` と `python3 tools/test_web.py` が PASS すること
- 実機で HARD 盤面（最大 27×17 マス）の掴みやすさ、パークのピンチ操作を確認
- プライバシーポリシー `privacy.html` を公開URLに置く
