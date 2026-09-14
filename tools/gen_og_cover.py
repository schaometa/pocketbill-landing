"""从 Play Store 的 feature graphic 生成 og-cover.png（社交分享封面 1200x630）。

背景：og-cover.png 是 og:image / twitter:image 指向的图，决定链接被分享到
微信/X/LinkedIn 时的卡片封面，但它本身不在网页上显示。

素材源（唯一真源）：D:/PocketBill/PIC/宣传图素材/成图/feature-graphic-1024x500.png
但该素材是 1024x500（2.05:1），而 OG 卡片标准是 1200x630（1.91:1）。
→ 按宽度放大到 1200（得 1200x586），再用「边缘行复制」上下各补 22px
  撑到 630。不裁切，内容零损失；背景是柔和渐变，补边看不出来。

用法：
    python tools/gen_og_cover.py --preview out.png           # 纯素材
    python tools/gen_og_cover.py --with-icon --preview o.png # 叠加 App 图标
    python tools/gen_og_cover.py --with-icon                 # 直接覆盖 og-cover.png
"""
import argparse
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = REPO / "og-cover.png"
ICON = REPO / "app-icon-512.png"
SRC = Path("D:/PocketBill/PIC/宣传图素材/成图/feature-graphic-1024x500.png")

TARGET = (1200, 630)

# 实测自 feature-graphic（1024x500）：字标 PocketBill x 97-478, y 107-164
SRC_WORDMARK_RIGHT = 478
SRC_WORDMARK_TOP = 107
SRC_WORDMARK_BOTTOM = 164
SRC_PHONE_LEFT = 590

ICON_CORNER_RATIO = 0.22
SHADOW_BLUR = 9
SHADOW_OFFSET = (0, 4)
SHADOW_ALPHA = 70


def rounded_mask(size: int, radius: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return m


def build_base() -> Image.Image:
    """feature graphic -> 1200x630，按宽度放大 + 上下补边（边缘行复制）。"""
    src = Image.open(SRC).convert("RGB")
    scale = TARGET[0] / src.width
    scaled = src.resize((TARGET[0], round(src.height * scale)), Image.LANCZOS)

    pad_total = TARGET[1] - scaled.height
    top = pad_total // 2
    canvas = Image.new("RGB", TARGET, (255, 255, 255))
    canvas.paste(scaled, (0, top))

    # 复用缩放图的首/末行向上下延伸：与本体无缝，渐变背景上看不出接缝
    first = scaled.crop((0, 0, scaled.width, 1))
    last = scaled.crop((0, scaled.height - 1, scaled.width, scaled.height))
    for i in range(top):
        canvas.paste(first, (0, i))
    for i in range(top + scaled.height, TARGET[1]):
        canvas.paste(last, (0, i))
    print(f"素材 {src.size} -> 放大 {scale:.4f} -> {scaled.size} -> 补边 {top}px 上下 -> {canvas.size}")
    return canvas


def add_icon(cover: Image.Image) -> Image.Image:
    """在字标右侧空隙放 App 图标（圆角 + 柔和投影），与字标垂直居中。"""
    scale = TARGET[0] / 1024
    pad_top = round((TARGET[1] - 500 * scale) / 2)

    wm_left = 97 * scale
    wm_right = SRC_WORDMARK_RIGHT * scale
    wm_top = SRC_WORDMARK_TOP * scale + pad_top
    wm_bottom = SRC_WORDMARK_BOTTOM * scale + pad_top
    phone_left = SRC_PHONE_LEFT * scale

    cap = wm_bottom - wm_top
    size = round(cap)
    gap = phone_left - wm_right
    x = round(wm_right + (gap - size) / 2)
    y = round((wm_top + wm_bottom) / 2 - size / 2)

    icon = Image.open(ICON).convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = rounded_mask(size, round(size * ICON_CORNER_RATIO))

    cover = cover.convert("RGBA")
    shadow = Image.new("RGBA", cover.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, SHADOW_ALPHA), (x + SHADOW_OFFSET[0], y + SHADOW_OFFSET[1]), mask)
    cover = Image.alpha_composite(cover, shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR)))

    layer = Image.new("RGBA", cover.size, (0, 0, 0, 0))
    layer.paste(icon, (x, y), mask)
    cover = Image.alpha_composite(cover, layer)

    print(f"图标 x={x} y={y} size={size}（字标 {round(wm_left)}-{round(wm_right)}，"
          f"手机卡片左缘 {round(phone_left)}，空隙 {round(gap)}px）")
    return cover.convert("RGB")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="只写预览文件，不覆盖 og-cover.png")
    ap.add_argument("--with-icon", action="store_true", help="叠加 App 图标")
    args = ap.parse_args()

    cover = build_base()
    if args.with_icon:
        cover = add_icon(cover)

    out = Path(args.preview) if args.preview else OUT
    if not args.preview:
        # 备份放到系统临时目录，避免污染仓库（原图本来也在 git 历史里）
        backup = Path(tempfile.gettempdir()) / "og-cover.prev.png"
        shutil.copy2(OUT, backup)
        print(f"已备份原图 -> {backup}")
    cover.save(out, optimize=True)
    print(f"已写出 {out}  {cover.size}")


if __name__ == "__main__":
    main()
