# dvd-menu-sample

家庭用 DVD プレイヤーで再生できる **クリック可能メニュー + BGM 付きの DVD-Video ISO** を、ffmpeg / dvdauthor / spumux / mkisofs だけで生成するサンプル。

![menu screenshot](docs/images/menu_screenshot.png)

## できること

- 章動画を放り込むだけで **クリックで章選択できるメニュー** 付き DVD-Video を生成
- メニュー画面表示中だけ流れる **BGM** を埋め込み
- 出力は `.iso` ファイルなので、そのまま DVD-R に焼ける / VLC で再生できる
- ffmpeg と dvdauthor 系コマンドだけで完結。macOS / Linux / WSL2 で同じスクリプトが動く

## 動作要件

| ツール | macOS (brew) | Debian/Ubuntu |
|---|---|---|
| ffmpeg | `brew install ffmpeg` | `apt install ffmpeg` |
| dvdauthor / spumux | `brew install dvdauthor` | `apt install dvdauthor` |
| mkisofs | `brew install cdrtools` | `apt install genisoimage` |
| Python 3 + Pillow | `pip install Pillow` | `apt install python3-pil` |

## クイックスタート

```bash
# 1. clone してディレクトリに入る
git clone https://github.com/NOGUD626/dvd-menu-sample.git
cd dvd-menu-sample

# 2. BGM 付きで一発生成 (任意の mp3 を指定)
BGM=/path/to/your_bgm.mp3 ./scripts/build_dvd.sh

# 3. 出来上がった ISO を確認
ls -la build/dvd_menu.iso
```

`build/dvd_menu.iso` が生成される。これを VLC で開けばメニュー → 章選択 → メニュー復帰、まで動く。

### BGM なしで作る

```bash
./scripts/build_dvd.sh   # 環境変数 BGM を指定しなければ無音メニュー
```

## 再生確認

```bash
# VLC で ISO を直接開く
vlc build/dvd_menu.iso

# mpv で VIDEO_TS フォルダから再生 (Linux のみ)
mpv dvd://0 --dvd-device=build/output_dvd

# lsdvd で DVD-Video の論理構造を確認
lsdvd build/output_dvd
```

## DVD-R に焼く (Linux)

```bash
growisofs -dvd-compat -Z /dev/sr0=build/dvd_menu.iso
```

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

このリポジトリの解説記事を Zenn に書いている:

- [📀 Linux/macOS の CLI ツールだけで「クリック可能メニュー + BGM 付き」DVD-Video を作る](https://zenn.dev/nogu_d626)

## 利用素材のクレジット

メニュー BGM のサンプルとして以下を想定している (リポジトリには含めない):

- **音楽: [BGMer](https://bgmer.net/)** — フリー BGM 素材。商用利用可・改変可・クレジット任意

`assets/bgm/` は `.gitignore` 対象。各自で好みの mp3 を用意して `BGM=...` で指定する。

## ライセンス

[MIT](./LICENSE)
