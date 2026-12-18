# animated-infographic-video

文章を入力に、カード図解のアニメーション動画（MP4＋GIF）を作るスキル。
手順とデザインの型は [SKILL.md](SKILL.md) を参照。

## 使い方

1. `assets/template.html` を作業ディレクトリにコピーし、タイトルとカード配列を差し替える
2. 作業ディレクトリで `npm install puppeteer-core`
3. レンダリングする（標準: 12秒・60fps・1080×1350）

```sh
node scripts/render.mjs index.html out 12 60
```

4. 中盤フレームを抜いて目視確認する

```sh
ffmpeg -ss 3 -i out.mp4 -frames:v 1 frame.jpg
```

前提: Node.js、Chromium（`CHROME_PATH` または playwright キャッシュ）、ffmpeg、Noto Sans CJK JP。
