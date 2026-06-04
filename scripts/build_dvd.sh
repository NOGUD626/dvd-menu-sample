#!/usr/bin/env bash
# クリック可能メニュー + BGM 付き DVD-Video ISO を生成するワンショットスクリプト。
#
# 使い方:
#   BGM=/path/to/bgm.mp3 ./scripts/build_dvd.sh
#
# 環境変数:
#   BGM         メニューBGMにする mp3 / wav / m4a ファイル (省略時は無音)
#   BUILD_DIR   作業ディレクトリ (default: ./build)
#   ISO_NAME    出力 ISO ファイル名 (default: dvd_menu.iso)
#
# 必要ツール: ffmpeg / dvdauthor / spumux / mkisofs / python3 + Pillow
set -euo pipefail

BUILD_DIR="${BUILD_DIR:-./build}"
ISO_NAME="${ISO_NAME:-dvd_menu.iso}"
BGM="${BGM:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

mkdir -p "${BUILD_DIR}"
cd "${BUILD_DIR}"

# ---------- 1. 章動画 (赤・緑・青の 5 秒テスト動画) ----------
echo "[1/6] 章動画を生成 (赤/緑/青、各 5 秒)"
for i in 1 2 3; do
  case "$i" in
    1) COLOR="red"   ;;
    2) COLOR="green" ;;
    3) COLOR="blue"  ;;
  esac
  ffmpeg -y -loglevel error \
    -f lavfi -i "color=c=${COLOR}:s=720x480:d=5:r=29.97" \
    -f lavfi -i "anullsrc=channel_layout=stereo:sample_rate=48000" \
    -target ntsc-dvd -shortest \
    "chapter${i}.mpg"
done

# ---------- 2. メニュー素材 (背景 PNG + ハイライト PNG) ----------
echo "[2/6] メニュー素材を Pillow で生成"
python3 "${ROOT_DIR}/src/make_menu_assets.py" \
  --title "DVD Menu Sample" \
  --count 3 \
  --outdir .

# ---------- 3. PNG → メニュー動画 MPEG-2 (BGM があれば乗せる) ----------
if [ -n "${BGM}" ] && [ -f "${BGM}" ]; then
  echo "[3/6] メニュー動画を生成 (BGM=${BGM})"
  # BGM の長さを取得 (ffprobe)
  DURATION=$(ffprobe -v error -show_entries format=duration \
    -of default=noprint_wrappers=1:nokey=1 "${BGM}" | cut -d. -f1)
  ffmpeg -y -loglevel error \
    -loop 1 -i menu_bg.png -i "${BGM}" \
    -t "${DURATION}" -target ntsc-dvd \
    -map 0:v -map 1:a \
    menu_bg.mpg
else
  echo "[3/6] メニュー動画を生成 (BGM なし、無音 10 秒)"
  ffmpeg -y -loglevel error \
    -loop 1 -i menu_bg.png \
    -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000 \
    -t 10 -target ntsc-dvd \
    menu_bg.mpg
fi

# ---------- 4. spumux でハイライトを多重化 ----------
echo "[4/6] spumux でハイライトを多重化"
cp "${ROOT_DIR}/examples/spumux.xml" .
spumux spumux.xml < menu_bg.mpg > menu_final.mpg 2> spumux.log
grep "Autodetect" spumux.log || true

# ---------- 5. dvdauthor で VIDEO_TS を生成 ----------
echo "[5/6] dvdauthor で VIDEO_TS を生成"
cp "${ROOT_DIR}/examples/dvd.xml" .
rm -rf output_dvd
VIDEO_FORMAT=NTSC dvdauthor -x dvd.xml 2>&1 \
  | grep -vE "(WARN: unknown mpeg2|STAT: VOBU|STAT: fixing)" \
  | tail -5

# ---------- 6. mkisofs で DVD-Video ISO 化 ----------
echo "[6/6] DVD-Video ISO を生成"
mkisofs -dvd-video -udf -o "${ISO_NAME}" -V "DVD_MENU" output_dvd 2>&1 | tail -2

echo ""
echo "=== 完了 ==="
ls -la "${ISO_NAME}"
echo ""
echo "macOS で再生確認:"
echo "  vlc ./${BUILD_DIR}/${ISO_NAME}"
echo "DVD-Video 構造の確認:"
echo "  lsdvd ./${BUILD_DIR}/output_dvd"
echo "DVD-R に焼く (要 外付け USB DVD ライター):"
echo "  - Windows: Explorer 右クリック → ディスクイメージの書き込み"
echo "  - Linux:   growisofs -dvd-compat -Z /dev/sr0=./${BUILD_DIR}/${ISO_NAME}"
