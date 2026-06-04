"""DVD メニュー用の素材 (背景 PNG + ハイライト PNG) を Pillow で生成する。

DVD-Video の規格:
- 解像度 720x480 (NTSC) / 720x576 (PAL)
- メニュー画面は MPEG-2 動画として VOB に格納される
- ボタンの「光る部分」は別レイヤー (サブピクチャ) として PNG から生成し、spumux で多重化する

このスクリプトは
- menu_bg.png      : 黄色背景 + ボタン枠 + ラベル
- highlight.png    : 透過 PNG、ボタン領域だけ着色 (spumux の autooutline=infer に渡す)
の2つを出力する。
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# DVD-Video NTSC の基本解像度
W, H = 720, 480

# フォントの候補 (macOS / Linux / Windows でそれぞれ存在するものを順に試す)
FONT_CANDIDATES = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arial.ttf",
]


@dataclass
class ButtonRect:
    """ボタンの矩形領域。"""
    x0: int
    y0: int
    x1: int
    y1: int
    label: str


def get_font(size: int) -> ImageFont.FreeTypeFont:
    """OS にある適当な英字フォントを順に試す。"""
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def layout_buttons(count: int, labels: list[str] | None = None) -> list[ButtonRect]:
    """章数に応じてボタン矩形を自動配置する。

    縦方向に等間隔で並べる単純なレイアウト。
    最大 6 個まで対応 (それ以上は別途ページ分割が望ましい)。
    """
    if labels is None:
        labels = [f"Chapter {i + 1}" for i in range(count)]
    assert len(labels) == count, "labels の数と count を一致させる"

    margin_x = 160
    top = 140
    btn_h = 80
    gap = 20
    return [
        ButtonRect(
            x0=margin_x,
            y0=top + i * (btn_h + gap),
            x1=W - margin_x,
            y1=top + i * (btn_h + gap) + btn_h,
            label=labels[i],
        )
        for i in range(count)
    ]


def make_background(buttons: list[ButtonRect], title: str, out_path: Path) -> None:
    """メニュー背景画像を生成する。"""
    img = Image.new("RGB", (W, H), (255, 215, 0))  # 黄色
    draw = ImageDraw.Draw(img)

    # タイトル
    title_font = get_font(48)
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, 30), title, fill=(0, 0, 0), font=title_font)

    # 各ボタン
    btn_font = get_font(40)
    for btn in buttons:
        draw.rounded_rectangle(
            (btn.x0, btn.y0, btn.x1, btn.y1),
            radius=12,
            fill=(255, 255, 255),
            outline=(0, 0, 0),
            width=3,
        )
        bbox = draw.textbbox((0, 0), btn.label, font=btn_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(
            (btn.x0 + (btn.x1 - btn.x0 - tw) // 2, btn.y0 + (btn.y1 - btn.y0 - th) // 2 - 5),
            btn.label,
            fill=(0, 0, 0),
            font=btn_font,
        )

    img.save(out_path)
    print(f"OK: {out_path} ({W}x{H})")


def make_highlight(buttons: list[ButtonRect], out_path: Path) -> None:
    """spumux 用ハイライト PNG を生成する。

    DVD サブピクチャは 4 色 (透明 + 3 色) しか使えない。
    spumux の autooutline="infer" は「非透明ピクセル領域」を矩形として認識して
    ボタンの当たり判定 (= リモコン/マウスでの選択領域) にしてくれる。

    各ボタン外周に細い線を引くだけにして、選択時に枠だけが「光る」見た目にする。
    """
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))  # 全透明
    draw = ImageDraw.Draw(img)

    HIGHLIGHT_COLOR = (0, 100, 255, 255)  # 青
    OUTLINE_WIDTH = 4

    for btn in buttons:
        for offset in range(OUTLINE_WIDTH):
            draw.rectangle(
                (btn.x0 - offset, btn.y0 - offset, btn.x1 + offset, btn.y1 + offset),
                outline=HIGHLIGHT_COLOR,
            )

    img.save(out_path)
    print(f"OK: {out_path} ({W}x{H})")


def main() -> None:
    parser = argparse.ArgumentParser(description="DVD メニュー素材を生成する")
    parser.add_argument("--title", default="DVD Menu", help="メニュー画面のタイトル")
    parser.add_argument("--count", type=int, default=3, help="ボタン数 (=章数)")
    parser.add_argument("--labels", nargs="+", default=None, help="ボタンのラベル一覧")
    parser.add_argument("--outdir", type=Path, default=Path("build"), help="出力ディレクトリ")
    args = parser.parse_args()

    args.outdir.mkdir(parents=True, exist_ok=True)
    buttons = layout_buttons(args.count, args.labels)
    make_background(buttons, args.title, args.outdir / "menu_bg.png")
    make_highlight(buttons, args.outdir / "highlight.png")


if __name__ == "__main__":
    main()
