"""把 App 图标合成进 og-cover.png（社交分享封面 1200x630）。

背景：og-cover.png 原本只有文字 + 手机截图，没有任何 App 图标，
导致链接在微信/X/LinkedIn 分享时卡片上没有品牌标识。

做法：在 "PocketBill" 字标右侧的留白处放一枚圆角 App 图标，
垂直与字标（cap height）居中对齐，形成「图标 + 字标」锁定组合。

用法：
    python tools/gen_og_cover.py                    # 输出到 og-cover.png（会先备份）
    python tools/gen_og_cover.py --preview out.png  # 只出预览，不动原图
"""
import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SRC_COVER = REPO / "og-cover.png"
ICON = REPO / "app-icon-512.png"

# 实测自 og-cover.png：字标 "PocketBill" 占 x 24..497, y 150..223
WORDMARK_RIGHT = 497
WORDMARK_TOP = 150
WORDMARK_BOTTOM = 223

ICON_SIZE = 76          # 与字标 cap height 73px 基本齐平
ICON_GAP = 33           # 字标右缘到图标左缘的间距
CORNER_RATIO = 0.22     # 圆角半径占图标边长比例（贴近系统图标观感）
SHADOW_BLUR = 9
SHADOW_OFFSET = (0, 4)
SHADOW_ALPHA = 70


def rounded_mask(size: int, radius: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="只写预览文件，不覆盖 og-cover.png")
    args = ap.parse_args()

    cover = Image.open(SRC_COVER).convert("RGBA")
    if cover.size != (1200, 630):
        raise SystemExit(f"og-cover.png 尺寸异常: {cover.size}，期望 (1200, 630)")

    icon = Image.open(ICON).convert("RGBA").resize(
        (ICON_SIZE, ICON_SIZE), Image.LANCZOS
    )
    radius = round(ICON_SIZE * CORNER_RATIO)
    mask = rounded_mask(ICON_SIZE, radius)

    x = WORDMARK_RIGHT + ICON_GAP
    # 与字标 cap height 垂直居中
    y = round((WORDMARK_TOP + WORDMARK_BOTTOM) / 2 - ICON_SIZE / 2)

    # 柔和投影（贴纸感，避免图标像浮在背景上）
    shadow = Image.new("RGBA", cover.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, SHADOW_ALPHA), (x + SHADOW_OFFSET[0], y + SHADOW_OFFSET[1]), mask)
    shadow = shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR))
    cover = Image.alpha_composite(cover, shadow)

    # 图标本体
    layer = Image.new("RGBA", cover.size, (0, 0, 0, 0))
    layer.paste(icon, (x, y), mask)
    cover = Image.alpha_composite(cover, layer)

    out = Path(args.preview) if args.preview else SRC_COVER
    if not args.preview:
        backup = SRC_COVER.with_suffix(".png.bak")
        if not backup.exists():
            shutil.copy2(SRC_COVER, backup)
            print(f"已备份原图 -> {backup.name}")
    cover.convert("RGB").save(out, quality=95)
    print(f"图标位置 x={x} y={y} size={ICON_SIZE} radius={radius}")
    print(f"已写出 {out}  {cover.size}")


if __name__ == "__main__":
    main()
