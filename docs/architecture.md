# アーキテクチャ

家庭用 DVD プレイヤー対応の **クリック可能メニュー + BGM 付き DVD-Video** を CLI ツール群だけで自動生成するパイプラインの解説。

## 全体パイプライン

```mermaid
flowchart LR
    A[章動画 mp4/mov] --> B[ffmpeg<br/>MPEG-2 NTSC 化]
    A2[BGM mp3] --> C
    A3[メニュー定義<br/>title + labels] --> P[Pillow<br/>素材生成]
    P --> P1[menu_bg.png]
    P --> P2[highlight.png]
    P1 --> C[ffmpeg<br/>背景動画化]
    C --> D[spumux<br/>ハイライト多重化]
    P2 --> D
    B --> E[dvdauthor<br/>VIDEO_TS 生成]
    D --> E
    E --> F[mkisofs<br/>DVD-Video ISO]
    F --> G{ターゲット}
    G -->|配布| H[ISO ファイル]
    G -->|焼く| I[growisofs<br/>DVD-R 書き込み]
```

## DVD-Video の構造

家庭用 DVD プレイヤーが理解できるのは **「DVD-Video 規格」** という決まりに従ったフォルダ構造。

```
DVD-R ルート
└── VIDEO_TS/
    ├── VIDEO_TS.IFO   ← VMG (Video Manager) の制御情報
    ├── VIDEO_TS.VOB   ← VMGM = メインメニューの映像 + 音声 + サブピクチャ
    ├── VIDEO_TS.BUP   ← IFO のバックアップ
    ├── VTS_01_0.IFO   ← Titleset 1 の制御情報
    ├── VTS_01_1.VOB   ← Titleset 1 = 本編動画 (章1, 2, 3...)
    └── VTS_01_0.BUP
```

- **VMGM (Video Manager Menu)** = ディスクのトップメニュー (= 今回のクリック可能メニュー)
- **Titleset** = 本編動画の入れ物。各 Title は章単位
- **VOB (Video OBject)** = MPEG-2 映像 + AC-3 音声 + サブピクチャ + ナビゲーションパケットを多重化したコンテナ
- **IFO (InFO file)** = VOB のどこに何があるか、ボタンを押すとどこにジャンプするかを記述したバイナリ

## メニュー画面の3層構造

DVD のクリック可能メニューは「**ボタンの絵**」「**当たり判定**」「**ハイライト**」の3層で出来ている。

```
┌────────────────────────────────────────┐
│ ① 背景動画 (menu_final.mpg)            │  ← ボタンの絵を描き込む
│      ┌──────────────────┐              │
│      │   Chapter 1      │              │
│      └──────────────────┘              │
│                                         │
│ ② サブピクチャ (highlight.png) ━━━━━━━ │  ← フォーカス時の光るレイヤー
│      (透過 PNG でボタン外周を着色)     │
│                                         │
│ ③ ボタン領域 (XML 座標)                │  ← マウスクリック / リモコン判定
│      <button>jump titleset 1 title 1;</button>
└────────────────────────────────────────┘
```

| 層 | ファイル | 役割 |
|---|---|---|
| ① 通常表示 | `menu_bg.png` → MPEG-2 動画化 | ボタンの絵をふだんから見せる |
| ② ハイライト | `highlight.png` (透過 PNG) | リモコンで選択中・マウスホバー中の色変化 |
| ③ ナビゲーション | `dvd.xml` の `<button>` | ボタン押下時に飛ぶ先 (titleset 1 title 1 など) |

## ボタン領域の自動検出

`spumux` の `autooutline="infer"` を使うと、ハイライト PNG の **非透明ピクセル領域から自動でクリック矩形を計算** してくれる。

例えば本リポジトリの `make_menu_assets.py` は各ボタン外周に細い青枠を描く:

```python
HIGHLIGHT_COLOR = (0, 100, 255, 255)  # 青

for btn in buttons:
    for offset in range(4):
        draw.rectangle(
            (btn.x0 - offset, btn.y0 - offset, btn.x1 + offset, btn.y1 + offset),
            outline=HIGHLIGHT_COLOR,
        )
```

これを `spumux` に渡すと、ログにこう出る:

```
INFO: Autodetect 0 = 157x136-564x224  ← Chapter 1
INFO: Autodetect 1 = 157x236-564x324  ← Chapter 2
INFO: Autodetect 2 = 157x336-564x424  ← Chapter 3
```

3 つの矩形が自動で抽出され、DVD ボタンとして登録される。

## 再生フロー (シーケンス)

```mermaid
sequenceDiagram
    actor User as 視聴者
    participant DVD as DVDプレイヤー
    participant VMGM as VMGMメニュー
    participant TS as Titleset 1
    Note over DVD: ディスク挿入
    DVD->>VMGM: VIDEO_TS.IFO 読込<br/>FPC (First Play Command)
    VMGM->>User: 黄色背景 + 3 ボタン + BGM 再生
    User->>VMGM: Chapter 1 をクリック / OK
    VMGM->>TS: jump titleset 1 title 1
    TS->>User: 赤画面 (5秒) + 無音
    Note over TS: post コマンド実行
    TS->>VMGM: call vmgm menu
    VMGM->>User: 黄色背景 + BGM 再開
```

## メニューと本編で別音声を持つ仕組み

DVD-Video は **VMGM (メニュー領域) と Titleset (本編領域) が独立した音声トラックを持つ** ように規格で決まっている。dvdauthor の XML 上では何も特別な指定をしなくても、各 VOB の中の AC-3 ストリームが領域ごとに切り替わる。

```
┌─ VMGM (メニュー領域) ─────────────────────┐
│  menu_final.mpg                            │
│    ├ 映像: MPEG-2 (黄色背景, 96秒)         │
│    ├ 音声: AC-3 ← BGM を変換したもの      │
│    └ サブピクチャ: ボタンhighlight         │
└────────────────────────────────────────────┘
┌─ Titleset 1 (本編領域) ───────────────────┐
│  chapter1.mpg │ 映像: 赤 / 音声: 無音AC-3  │
│  chapter2.mpg │ 映像: 緑 / 音声: 無音AC-3  │
│  chapter3.mpg │ 映像: 青 / 音声: 無音AC-3  │
└────────────────────────────────────────────┘
```

領域の境界 (メニュー → 章 → メニュー) を跨ぐと音声が自動的に切り替わる。

## 使用ツールの責務分担

| ツール | 役割 | 入力 | 出力 |
|---|---|---|---|
| **Pillow (Python)** | 静的画像生成 | 章数・タイトル | `menu_bg.png`, `highlight.png` |
| **ffmpeg** | エンコード | PNG, mp3, mp4 | DVD 準拠 MPEG-2 |
| **spumux** | サブピクチャ多重化 | MPEG-2 + 透過 PNG | サブピクチャ付き MPEG-2 |
| **dvdauthor** | DVD-Video オーサリング | XML + MPEG-2 | `VIDEO_TS/` フォルダ |
| **mkisofs** | UDF/DVD-Video ISO 化 | `VIDEO_TS/` | `.iso` |
| **growisofs** | DVD-R 書き込み (Linux) | `.iso` | 物理 DVD-R |
