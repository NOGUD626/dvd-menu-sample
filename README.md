# dvd-menu-sample

家庭用 DVD プレイヤーで再生できる **クリック可能メニュー + BGM 付きの DVD-Video ISO** を、ffmpeg / dvdauthor / spumux / mkisofs だけで生成する macOS 向けサンプル。

![メニュー画面 Chapter 1 ハイライト](docs/images/menu_chapter1_highlight.png)

*VLC で再生中のメニュー画面。選択中の Chapter 1 の外周が青枠で光っている。*

## 成果物

### メニュー画面

| メニュー (Chapter 1 ハイライト) |
|---|
| ![menu](docs/images/menu_chapter1_highlight.png) |

### 各章再生中

| Chapter 1 | Chapter 2 | Chapter 3 |
|---|---|---|
| ![chapter1](docs/images/playing_chapter1.png) | ![chapter2](docs/images/playing_chapter2.png) | ![chapter3](docs/images/playing_chapter3.png) |
| 赤 5秒 | 緑 5秒 | 青 5秒 |

### 動作デモ GIF

<!-- TODO: メニュー → 章選択 → メニュー復帰の操作を録画した GIF を docs/images/demo.gif として配置 -->

> 🎞️ ここに動作デモ GIF を貼る予定 (`docs/images/demo.gif`)

## できること

- 章動画を放り込むだけで **クリックで章選択できるメニュー** 付き DVD-Video を生成
- メニュー画面表示中だけ流れる **BGM** を埋め込み
- 出力は `.iso` ファイルなので、そのまま DVD-R に焼ける / VLC で再生できる
- macOS で CLI 完結 (Apple Silicon / Intel どちらも可)

## 動作要件 (macOS)

```bash
brew install ffmpeg dvdauthor cdrtools lsdvd
pip3 install Pillow
```

| パッケージ | 内訳 |
|---|---|
| `ffmpeg` | エンコード本体 |
| `dvdauthor` | dvdauthor / spumux が同梱 |
| `cdrtools` | mkisofs |
| `lsdvd` | DVD-Video 構造検証 (任意) |
| `Pillow` | メニュー画像生成 |

## クイックスタート

```bash
# 1. clone してディレクトリに入る
git clone https://github.com/NOGUD626/dvd-menu-sample.git
cd dvd-menu-sample

# 2. BGM 付きで一発生成 (任意の mp3 を指定)
BGM=/path/to/your_bgm.mp3 ./scripts/build_dvd.sh

# 3. 出来上がった ISO を再生確認
vlc build/dvd_menu.iso
```

`build/dvd_menu.iso` が生成される。VLC で開けばメニュー → 章選択 → メニュー復帰、まで動く。

### BGM なしで作る

```bash
./scripts/build_dvd.sh   # 環境変数 BGM を指定しなければ無音メニュー
```

## 再生確認

```bash
# VLC で ISO を直接開く
vlc build/dvd_menu.iso

# DVD-Video の論理構造を確認
lsdvd build/output_dvd

# VOB の中身 (dvd_nav_packet と dvd_subtitle が入っていれば OK)
ffprobe -v error -show_streams build/output_dvd/VIDEO_TS/VIDEO_TS.VOB \
  | grep codec_name
```

## DVD-R に焼く

macOS の現行モデルには内蔵 DVD ドライブがない。**外付け USB DVD ライター** を用意するか、書き込みだけ Windows / Linux マシンに任せる:

- **Windows**: Explorer 右クリック → 「ディスクイメージの書き込み」
- **Linux**: `growisofs -dvd-compat -Z /dev/sr0=build/dvd_menu.iso`

## リポジトリ構成

```
dvd-menu-sample/
├── README.md              ← この記事
├── LICENSE                ← MIT
├── docs/
│   ├── architecture.md    ← アーキテクチャ図 + 仕組みの解説
│   └── images/            ← スクリーンショット
├── src/
│   └── make_menu_assets.py ← Pillow で背景 PNG + ハイライト PNG 生成
├── examples/
│   ├── dvd.xml            ← dvdauthor の XML サンプル
│   └── spumux.xml         ← spumux の設定サンプル
└── scripts/
    └── build_dvd.sh       ← 章動画生成 → メニュー → ISO までワンショット
```

## 仕組み

詳しくは [docs/architecture.md](docs/architecture.md) を参照。要約すると:

1. **Pillow** でボタン枠付きの背景 PNG とハイライト用透過 PNG を生成
2. **ffmpeg** で PNG + BGM を NTSC DVD 準拠の MPEG-2 動画化
3. **spumux** でハイライト PNG をサブピクチャとして MPEG-2 に多重化
4. **dvdauthor** で `<button>` を含む XML から `VIDEO_TS/` を生成
5. **mkisofs** で UDF/DVD-Video の ISO 化

ボタンクリックの仕組みは **DVD-Video 規格のサブピクチャ + ボタン領域** で実現していて、家庭用 DVD プレイヤーや VLC で「マウスクリックで章選択 → 章再生 → メニュー復帰」が動く。

## 関連記事

このリポジトリの解説記事を Zenn に書いた:

- [📀 ffmpeg + dvdauthor で家庭用 DVD プレイヤー対応のクリック可能メニュー付き DVD-Video を作る](https://zenn.dev/nogu_d626)

## 利用素材のクレジット

メニュー BGM のサンプルとして以下を想定している (リポジトリには含めない):

- **音楽: [BGMer](https://bgmer.net/)** — フリー BGM 素材。商用利用可・改変可・クレジット任意

`assets/bgm/` は `.gitignore` 対象。各自で好みの mp3 を用意して `BGM=...` で指定する。

## ライセンス

[MIT](./LICENSE)
